"""
backend/tests/test_ml.py
Unit tests for ML preprocessing and model definitions.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import pytest
import torch
from PIL import Image
import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))


# ── Model Architecture Tests ──────────────────────────────────────────────────
def test_custom_cnn_output_shape():
    from ml.training.models import build_custom_cnn
    model = build_custom_cnn(num_classes=4)
    model.eval()
    x = torch.randn(2, 3, 224, 224)
    with torch.no_grad():
        out = model(x)
    assert out.shape == (2, 4), f"Expected (2, 4), got {out.shape}"


def test_resnet50_output_shape():
    from ml.training.models import build_resnet50
    model = build_resnet50(num_classes=4, pretrained=False)
    model.eval()
    x = torch.randn(1, 3, 224, 224)
    with torch.no_grad():
        out = model(x)
    assert out.shape == (1, 4)


def test_vgg16_output_shape():
    from ml.training.models import build_vgg16
    model = build_vgg16(num_classes=4, pretrained=False)
    model.eval()
    x = torch.randn(1, 3, 224, 224)
    with torch.no_grad():
        out = model(x)
    assert out.shape == (1, 4)


def test_focal_loss_valid():
    from ml.training.models import FocalLoss
    loss_fn = FocalLoss(gamma=2.0)
    logits = torch.randn(8, 4)
    labels = torch.randint(0, 4, (8,))
    loss = loss_fn(logits, labels)
    assert loss.item() > 0
    assert not torch.isnan(loss)


def test_custom_cnn_num_classes_7():
    """Custom CNN should work for any number of output classes."""
    from ml.training.models import build_custom_cnn
    model = build_custom_cnn(num_classes=7)
    x = torch.randn(1, 3, 224, 224)
    with torch.no_grad():
        out = model(x)
    assert out.shape == (1, 7)


# ── Preprocessing Tests ───────────────────────────────────────────────────────
def test_train_transform_output_tensor():
    from ml.preprocessing.dataset_loader import get_train_transform
    tf = get_train_transform(image_size=224, augment=True)
    img = Image.fromarray(np.random.randint(0, 255, (256, 256, 3), dtype=np.uint8))
    t = tf(img)
    assert isinstance(t, torch.Tensor)
    assert t.shape == (3, 224, 224)


def test_val_transform_no_augmentation():
    """Val transform should always return exactly 224×224."""
    from ml.preprocessing.dataset_loader import get_val_transform
    tf = get_val_transform(image_size=224)
    for _ in range(5):
        img = Image.fromarray(np.random.randint(0, 255, (300, 400, 3), dtype=np.uint8))
        t = tf(img)
        assert t.shape == (3, 224, 224)


def test_transforms_normalize_range():
    """After ImageNet normalization, values should be roughly in [-3, 3]."""
    from ml.preprocessing.dataset_loader import get_val_transform
    tf = get_val_transform()
    img = Image.fromarray((np.ones((224, 224, 3)) * 128).astype(np.uint8))
    t = tf(img)
    assert t.min().item() > -4.0
    assert t.max().item() < 4.0


# ── Grad-CAM structural test ──────────────────────────────────────────────────
def test_gradcam_generates_heatmap():
    """GradCAM should produce a 2D array in [0,1]."""
    import unittest.mock as mock
    import os
    with mock.patch.dict(os.environ, {
        "SUPABASE_URL": "https://mock.supabase.co",
        "SUPABASE_SERVICE_KEY": "mock-key",
        "SUPABASE_JWT_SECRET": "mock-secret-32-chars-xxxxxxxxxx",
    }):
        from backend.app.ml.model_registry import GradCAM, CustomCNN
    model = CustomCNN(num_classes=4)
    # Last conv layer
    target = None
    for m in reversed(list(model.features.children())):
        import torch.nn as nn
        if isinstance(m, nn.Conv2d):
            target = m
            break
    assert target is not None
    gcam = GradCAM(model, target)
    x = torch.randn(1, 3, 224, 224, requires_grad=True)
    cam = gcam.generate(x, class_idx=0)
    gcam.remove()
    assert cam.ndim == 2
    assert cam.min() >= 0.0
    assert cam.max() <= 1.0 + 1e-6


def test_model_registry_resolves_task_aliases():
    from backend.app.ml.model_registry import ModelRegistry

    registry = ModelRegistry()
    assert registry.normalize_model_name("chest_xray") == "ChestXRayResNet50"
    assert registry.normalize_model_name("brain_mri") == "ResNet50"
    assert registry.normalize_model_name("not-a-model") is None


@pytest.mark.parametrize(
    ("filename", "model_name", "expected_scan_hint"),
    [
        ("chest_xray_001.png", "ResNet50", "Chest X-ray"),
        ("brain_mri_001.jpg", "ChestXRayResNet50", "Brain MRI"),
    ],
)
def test_scan_filename_mismatch_is_rejected(filename, model_name, expected_scan_hint):
    from fastapi import HTTPException
    from app.services.analysis_service import validate_scan_filename

    with pytest.raises(HTTPException) as exc_info:
        validate_scan_filename(filename, model_name)
    assert exc_info.value.status_code == 422
    assert expected_scan_hint in exc_info.value.detail


def test_ambiguous_filename_is_allowed_for_explicit_user_selection():
    from app.services.analysis_service import validate_scan_filename

    validate_scan_filename("scan_001.png", "ResNet50")
    validate_scan_filename("scan_002.png", "ChestXRayResNet50")


def test_model_registry_exposes_missing_checkpoint_reason(tmp_path, monkeypatch):
    from app.core.config import settings
    from backend.app.ml.model_registry import ModelRegistry

    monkeypatch.setattr(settings, "CHECKPOINT_DIR", tmp_path)
    registry = ModelRegistry()
    registry.load_all()

    chest_status = registry.get_metadata("ChestXRayResNet50")
    assert chest_status["status"] == "unavailable"
    assert "Checkpoint missing" in chest_status["reason"]
    assert "ChestXRayResNet50_chest_xray_best.pt" in chest_status["reason"]


def test_gemini_observation_rejects_missing_api_key(monkeypatch):
    import asyncio
    from fastapi import HTTPException
    from app.core.config import settings
    from app.services.vision_service import _request_gemini

    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(_request_gemini("aW1hZ2U=", "image/jpeg", "chest_xray"))
    assert exc_info.value.status_code == 503
    assert "GEMINI_API_KEY" in exc_info.value.detail


def test_gemini_observation_parses_structured_response(monkeypatch):
    import asyncio
    import json
    from unittest.mock import patch
    from app.core.config import settings
    from app.services.vision_service import _request_gemini

    observation_json = json.dumps({
        "summary": "Preliminary visual summary.",
        "image_quality": "Adequate for limited review.",
        "observations": ["Visible lung fields."],
        "possible_abnormalities": [],
        "limitations": ["Single view."],
    })

    class FakeResponse:
        status_code = 200
        is_error = False

        def json(self):
            return {"candidates": [{"content": {"parts": [{"text": observation_json}]}}]}

    class FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def post(self, url, headers, json):
            assert "gemini-3.5-flash-lite:generateContent" in url
            assert headers["x-goog-api-key"] == "test-key-not-a-credential"
            assert json["generationConfig"]["responseMimeType"] == "application/json"
            assert "confidence" not in json["generationConfig"]["responseSchema"]["properties"]
            return FakeResponse()

    monkeypatch.setattr(settings, "GEMINI_API_KEY", "test-key-not-a-credential")
    with patch("app.services.vision_service.httpx.AsyncClient", return_value=FakeClient()):
        parsed = asyncio.run(_request_gemini("aW1hZ2U=", "image/jpeg", "chest_xray"))
    assert parsed.summary == "Preliminary visual summary."
    assert parsed.possible_abnormalities == []


@pytest.mark.parametrize(
    ("status_code", "expected_status", "expected_message"),
    [
        (401, 502, "API key not valid"),
        (429, 503, "rate limit"),
    ],
)
def test_gemini_observation_reports_provider_failures(
    monkeypatch, status_code, expected_status, expected_message
):
    import asyncio
    from unittest.mock import patch
    from fastapi import HTTPException
    from app.core.config import settings
    from app.services.vision_service import _request_gemini

    class FakeResponse:
        is_error = True

        def __init__(self):
            self.status_code = status_code

        def json(self):
            return {"error": {"message": "API key not valid."}}

    class FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def post(self, *_args, **_kwargs):
            return FakeResponse()

    monkeypatch.setattr(settings, "GEMINI_API_KEY", "test-key-not-a-credential")
    with patch("app.services.vision_service.httpx.AsyncClient", return_value=FakeClient()):
        with pytest.raises(HTTPException) as exc_info:
            asyncio.run(_request_gemini("aW1hZ2U=", "image/jpeg", "chest_xray"))
    assert exc_info.value.status_code == expected_status
    assert expected_message.lower() in exc_info.value.detail.lower()


def test_gemini_provider_error_redacts_configured_key(monkeypatch):
    import asyncio
    from unittest.mock import patch
    from fastapi import HTTPException
    from app.core.config import settings
    from app.services.vision_service import _request_gemini

    class FakeResponse:
        status_code = 403
        is_error = True

        def json(self):
            return {"error": {"message": "Key test-key-not-a-credential is invalid."}}

    class FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def post(self, *_args, **_kwargs):
            return FakeResponse()

    monkeypatch.setattr(settings, "GEMINI_API_KEY", "test-key-not-a-credential")
    with patch("app.services.vision_service.httpx.AsyncClient", return_value=FakeClient()):
        with pytest.raises(HTTPException) as exc_info:
            asyncio.run(_request_gemini("aW1hZ2U=", "image/jpeg", "chest_xray"))
    assert "invalid" in exc_info.value.detail
    assert "test-key-not-a-credential" not in exc_info.value.detail


def test_upload_validation_rejects_non_image():
    import asyncio
    import io
    from fastapi import HTTPException, UploadFile
    from app.services.analysis_service import validate_and_save_upload

    upload = UploadFile(filename="not-an-image.png", file=io.BytesIO(b"not an image"))
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(validate_and_save_upload(upload))
    assert exc_info.value.status_code == 400
