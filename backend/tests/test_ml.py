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
