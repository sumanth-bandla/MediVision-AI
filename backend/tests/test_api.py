"""
backend/tests/test_api.py
Tests for FastAPI endpoints — authentication, upload, models, history.
"""
import pytest
from fastapi.testclient import TestClient
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

# ── Mock Supabase before import ───────────────────────────────────────────────
import unittest.mock as mock

with mock.patch.dict("os.environ", {
    "DEBUG": "false",
    "SUPABASE_URL": "https://mock.supabase.co",
    "SUPABASE_SERVICE_KEY": "mock-key",
    "SUPABASE_JWT_SECRET": "mock-secret-32-chars-xxxxxxxxxx",
}):
    from app.main import app

client = TestClient(app, raise_server_exceptions=False)


# ── Health ────────────────────────────────────────────────────────────────────
def test_health_ok():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "torch_version" in data
    assert "cuda_available" in data
    assert isinstance(data["models_loaded"], int)


def test_health_contains_version():
    resp = client.get("/api/health")
    assert resp.json()["version"] == "1.0.0"


# ── Authentication guard ──────────────────────────────────────────────────────
def test_analyze_requires_auth():
    resp = client.post("/api/analyze")
    assert resp.status_code in (401, 403, 422)


@pytest.mark.parametrize("path", [
    "/api/analyze/chest-xray",
    "/api/analyze/brain-mri",
    "/api/analyze/observations",
])
def test_task_analysis_routes_require_auth(path):
    resp = client.post(path)
    assert resp.status_code in (401, 403, 422)


def test_task_routes_select_their_matching_classifier(monkeypatch):
    from app.api import analyze
    from app.core.security import get_current_user

    calls = []

    async def fake_run_analysis(file, model_name, save, user_id, access_token):
        calls.append((model_name, save, user_id, access_token))
        return {"model_name": model_name}

    monkeypatch.setattr(analyze, "run_analysis", fake_run_analysis)
    monkeypatch.setitem(
        app.dependency_overrides,
        get_current_user,
        lambda: {"id": "test-user", "access_token": "test-user-token"},
    )

    chest = client.post(
        "/api/analyze/chest-xray",
        files={"file": ("chest_xray.png", b"test", "image/png")},
    )
    brain = client.post(
        "/api/analyze/brain-mri",
        files={"file": ("brain_mri.png", b"test", "image/png")},
    )

    assert chest.status_code == 200
    assert brain.status_code == 200
    assert chest.json()["model_name"] == "ChestXRayResNet50"
    assert brain.json()["model_name"] == "ResNet50"
    assert calls == [
        ("ChestXRayResNet50", True, "test-user", "test-user-token"),
        ("ResNet50", True, "test-user", "test-user-token"),
    ]


def test_model_status_requires_auth():
    resp = client.get("/api/models/status")
    assert resp.status_code in (401, 403)


def test_history_requires_auth():
    resp = client.get("/api/history")
    assert resp.status_code in (401, 403)


def test_models_requires_auth():
    resp = client.get("/api/models")
    assert resp.status_code in (401, 403)


def test_compare_requires_auth():
    resp = client.get("/api/models/compare")
    assert resp.status_code in (401, 403)


def test_dashboard_stats_requires_auth():
    resp = client.get("/api/dashboard/stats")
    assert resp.status_code in (401, 403)


def test_dataset_info_requires_auth():
    resp = client.get("/api/dataset/info")
    assert resp.status_code in (401, 403)


# ── Invalid file upload ───────────────────────────────────────────────────────
def test_analyze_invalid_file_type():
    """Should reject non-image files."""
    # Even without auth, 401 is expected before reaching file validation
    files = {"file": ("test.pdf", b"%PDF-1.4", "application/pdf")}
    resp = client.post("/api/analyze", files=files, data={"model_name": "ResNet50"})
    assert resp.status_code in (400, 401, 403, 422)


def test_analyze_missing_file():
    """Should return 422 when no file is provided."""
    resp = client.post("/api/analyze", data={"model_name": "ResNet50"})
    assert resp.status_code in (401, 422)


# ── Unknown routes ────────────────────────────────────────────────────────────
def test_404_for_unknown_route():
    resp = client.get("/api/nonexistent")
    assert resp.status_code == 404


def test_gradcam_route_serves_only_uuid_named_files(tmp_path, monkeypatch):
    import uuid
    from PIL import Image
    from app.core.config import settings

    monkeypatch.setattr(settings, "GRADCAM_OUTPUT_DIR", tmp_path)
    image_id = str(uuid.uuid4())
    Image.new("RGB", (4, 4), color="white").save(tmp_path / f"{image_id}.jpg")

    response = client.get(f"/api/gradcam/{image_id}")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"
    assert client.get("/api/gradcam/not-a-uuid").status_code == 404


# ── Report endpoint ───────────────────────────────────────────────────────────
def test_report_requires_auth():
    resp = client.post("/api/reports/generate", json={"analysis_id": "fake-id"})
    assert resp.status_code in (401, 403)
