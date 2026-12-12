import asyncio
import io
import sys
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

from fastapi import UploadFile
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent.parent))


def test_missing_postgrest_table_error_recommends_config_and_schema_reload():
    from app.services.analysis_service import _save_error

    error = SimpleNamespace(code="PGRST205")
    response = _save_error(error)

    assert response.status_code == 503
    assert "NOTIFY pgrst, 'reload config'" in response.detail
    assert "NOTIFY pgrst, 'reload schema'" in response.detail


def test_user_supabase_uses_publishable_key_and_closes_client(monkeypatch):
    from app.core.config import settings
    from app.database import supabase_client

    calls = {}

    class FakeSession:
        closed = False

        def close(self):
            self.closed = True

    class FakePostgrest:
        def __init__(self):
            self.session = FakeSession()

        def auth(self, token):
            calls["token"] = token

    class FakeClient:
        def __init__(self):
            self.postgrest = FakePostgrest()

    client = FakeClient()

    def fake_create_client(url, key):
        calls["url"] = url
        calls["key"] = key
        return client

    monkeypatch.setattr(settings, "SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setattr(settings, "SUPABASE_PUBLISHABLE_KEY", "publishable-test-key")
    monkeypatch.setattr(settings, "SUPABASE_SECRET_KEY", "")
    monkeypatch.setattr(supabase_client, "create_client", fake_create_client)

    with supabase_client.get_user_supabase("user-access-token") as scoped_client:
        assert scoped_client is client

    assert calls == {
        "url": "https://example.supabase.co",
        "key": "publishable-test-key",
        "token": "user-access-token",
    }
    assert client.postgrest.session.closed


def test_current_user_exposes_verified_token_for_rls(monkeypatch):
    from fastapi.security import HTTPAuthorizationCredentials
    from app.core.config import settings
    from app.core import security

    calls = {}

    class FakeResponse:
        status_code = 200
        is_error = False

        def json(self):
            return {"id": "authenticated-user-id", "email": "user@example.test"}

    class FakeAsyncClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def get(self, url, headers):
            calls["url"] = url
            calls["headers"] = headers
            return FakeResponse()

    monkeypatch.setattr(settings, "SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setattr(settings, "SUPABASE_PUBLISHABLE_KEY", "publishable-test-key")
    monkeypatch.setattr(security.httpx, "AsyncClient", lambda timeout: FakeAsyncClient())

    token = "verified-user-access-token"
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
    user = asyncio.run(security.get_current_user(credentials))

    assert user["id"] == "authenticated-user-id"
    assert user["access_token"] == token
    assert calls["headers"]["Authorization"] == f"Bearer {token}"


def test_analysis_returns_result_before_saving_and_retry_saves_with_user_jwt(monkeypatch):
    from app.core.config import settings
    from app.services import analysis_service

    state = {"rows": [], "predict_calls": 0, "tokens": []}

    class FakeQuery:
        def __init__(self):
            self.operation = None
            self.filters = {}

        def select(self, *_args, **_kwargs):
            self.operation = "select"
            return self

        def eq(self, key, value):
            self.filters[key] = value
            return self

        def maybe_single(self):
            return self

        def insert(self, row):
            self.row = row
            self.operation = "insert"
            return self

        def execute(self):
            if self.operation == "select":
                existing = next(
                    (
                        row for row in state["rows"]
                        if all(row.get(key) == value for key, value in self.filters.items())
                    ),
                    None,
                )
                return SimpleNamespace(data={"id": existing["id"]} if existing else None)
            state["rows"].append(self.row)
            return SimpleNamespace(data=[self.row])

    class FakeSupabase:
        def table(self, name):
            assert name == "analyses"
            return FakeQuery()

    @contextmanager
    def fake_user_supabase(access_token):
        state["tokens"].append(access_token)
        yield FakeSupabase()

    class FakeRegistry:
        def normalize_model_name(self, _model_name):
            return "ResNet50"

        def is_loaded(self, _model_name):
            return True

        def predict(self, _model_name, _image, generate_gradcam):
            assert generate_gradcam
            state["predict_calls"] += 1
            return {
                "predicted_class": "glioma",
                "predicted_label": "Glioma",
                "confidence": 0.9,
                "probabilities": {"glioma": 0.9, "meningioma": 0.1},
                "inference_time_ms": 12.0,
                "dataset": "Brain Tumor MRI",
                "disclaimer": "Research use only.",
            }

    monkeypatch.setattr(settings, "SUPABASE_SECRET_KEY", "")
    monkeypatch.setattr(analysis_service, "registry", FakeRegistry())
    monkeypatch.setattr(analysis_service, "get_user_supabase", fake_user_supabase)

    image_bytes = io.BytesIO()
    Image.new("RGB", (64, 64), color="white").save(image_bytes, format="JPEG")
    image_bytes.seek(0)
    upload = UploadFile(filename="sample.jpg", file=image_bytes)

    result = asyncio.run(
        analysis_service.run_analysis(
            upload,
            "ResNet50",
            True,
            "authenticated-user-id",
            "user-access-token",
        )
    )

    assert result["predicted_class"] == "glioma"
    assert result["history_saved"] is False
    assert result["history_status"] == "pending"
    assert state["rows"] == []

    saved = asyncio.run(
        analysis_service.retry_save_analysis(
            result["id"], "authenticated-user-id", "user-access-token"
        )
    )

    assert saved["history_saved"] is True
    assert state["tokens"] == ["user-access-token"]
    assert state["predict_calls"] == 1
    assert len(state["rows"]) == 1
    row = state["rows"][0]
    assert row["user_id"] == "authenticated-user-id"
    assert row["scan_type"] == "brain_mri"
    assert row["image_filename"] == "sample.jpg"
    assert row["prediction"] == "glioma"
    assert row["findings"]["predicted_label"] == "Glioma"
    assert row["ai_provider"] == "PyTorch"
    assert row["analysis_status"] == "completed"

    duplicate_retry = asyncio.run(
        analysis_service.retry_save_analysis(
            result["id"], "authenticated-user-id", "user-access-token"
        )
    )
    assert duplicate_retry["history_saved"] is True
    assert len(state["rows"]) == 1


def test_failed_history_save_keeps_pending_analysis_for_retry(monkeypatch):
    from app.services import analysis_service

    state = {"fail_insert": True, "rows": [], "predict_calls": 0}

    class DatabaseError(Exception):
        code = "42501"

    class FakeQuery:
        def __init__(self):
            self.operation = None
            self.filters = {}

        def select(self, *_args, **_kwargs):
            self.operation = "select"
            return self

        def eq(self, key, value):
            self.filters[key] = value
            return self

        def maybe_single(self):
            return self

        def insert(self, row):
            self.operation = "insert"
            self.row = row
            return self

        def execute(self):
            if self.operation == "select":
                existing = next(
                    (
                        row for row in state["rows"]
                        if all(row.get(key) == value for key, value in self.filters.items())
                    ),
                    None,
                )
                return SimpleNamespace(data={"id": existing["id"]} if existing else None)
            if state["fail_insert"]:
                raise DatabaseError("permission denied")
            state["rows"].append(self.row)
            return SimpleNamespace(data=[self.row])

    class FakeSupabase:
        def table(self, _name):
            return FakeQuery()

    @contextmanager
    def fake_user_supabase(_access_token):
        yield FakeSupabase()

    class FakeRegistry:
        def normalize_model_name(self, _model_name):
            return "ResNet50"

        def is_loaded(self, _model_name):
            return True

        def predict(self, _model_name, _image, generate_gradcam):
            state["predict_calls"] += 1
            return {
                "predicted_class": "glioma",
                "predicted_label": "Glioma",
                "confidence": 0.9,
                "probabilities": {"glioma": 0.9},
                "inference_time_ms": 12.0,
                "dataset": "Brain Tumor MRI",
                "disclaimer": "Research use only.",
            }

    monkeypatch.setattr(analysis_service, "registry", FakeRegistry())
    monkeypatch.setattr(analysis_service, "get_user_supabase", fake_user_supabase)

    image_bytes = io.BytesIO()
    Image.new("RGB", (64, 64), color="white").save(image_bytes, format="JPEG")
    image_bytes.seek(0)
    upload = UploadFile(filename="retry.jpg", file=image_bytes)
    result = asyncio.run(
        analysis_service.run_analysis(
            upload, "ResNet50", True, "authenticated-user-id", "user-access-token"
        )
    )

    from fastapi import HTTPException

    try:
        asyncio.run(
            analysis_service.retry_save_analysis(
                result["id"], "authenticated-user-id", "user-access-token"
            )
        )
        assert False, "Expected the RLS failure to be returned"
    except HTTPException as exc:
        assert exc.status_code == 403

    assert result["predicted_class"] == "glioma"
    assert analysis_service.pending_analyses.get(
        "authenticated-user-id", result["id"]
    ) is not None

    state["fail_insert"] = False
    retry_result = asyncio.run(
        analysis_service.retry_save_analysis(
            result["id"], "authenticated-user-id", "user-access-token"
        )
    )
    assert retry_result["history_saved"] is True
    assert state["predict_calls"] == 1
    assert len(state["rows"]) == 1


def test_analysis_returns_gradcam_url_for_the_generated_file(monkeypatch, tmp_path):
    from app.core.config import settings
    from app.services import analysis_service
    import uuid

    upload_dir = tmp_path / "uploads"
    gradcam_dir = tmp_path / "gradcam"
    gradcam_dir.mkdir()
    gradcam_id = str(uuid.uuid4())
    gradcam_path = gradcam_dir / f"{gradcam_id}.jpg"
    Image.new("RGB", (8, 8), color="red").save(gradcam_path)
    monkeypatch.setattr(settings, "TEMP_UPLOAD_DIR", upload_dir)
    monkeypatch.setattr(settings, "GRADCAM_OUTPUT_DIR", gradcam_dir)

    class FakeRegistry:
        def normalize_model_name(self, _model_name):
            return "ResNet50"

        def is_loaded(self, _model_name):
            return True

        def predict(self, _model_name, _image, generate_gradcam):
            assert generate_gradcam
            return {
                "predicted_class": "glioma",
                "predicted_label": "Glioma",
                "confidence": 0.9,
                "probabilities": {"glioma": 0.9},
                "inference_time_ms": 12.0,
                "dataset": "Brain Tumor MRI",
                "disclaimer": "Research use only.",
                "gradcam_path": str(gradcam_path),
            }

    monkeypatch.setattr(analysis_service, "registry", FakeRegistry())

    image_bytes = io.BytesIO()
    Image.new("RGB", (64, 64), color="white").save(image_bytes, format="JPEG")
    image_bytes.seek(0)
    result = asyncio.run(
        analysis_service.run_analysis(
            UploadFile(filename="scan.jpg", file=image_bytes),
            "ResNet50",
            False,
            "authenticated-user-id",
            "user-access-token",
        )
    )

    assert result["gradcam_status"] == "ready"
    assert result["gradcam_url"] == f"/api/gradcam/{gradcam_id}"
    assert "gradcam_path" not in result
