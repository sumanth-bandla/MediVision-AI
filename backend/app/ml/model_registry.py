# backend/app/ml/model_registry.py
"""
Singleton model registry that loads PyTorch checkpoints into memory
and provides inference and Grad-CAM for all three architectures.
"""
from __future__ import annotations
import os
import json
import time
import uuid
import logging
from pathlib import Path
from typing import Optional

import numpy as np
import torch
import torch.nn as nn
import torchvision.transforms as transforms
from PIL import Image

from app.core.config import settings

logger = logging.getLogger(__name__)

# ─── Dataset metadata ────────────────────────────────────────────────────────
BRAIN_TUMOR_CLASSES = ["glioma", "meningioma", "notumor", "pituitary"]
BRAIN_TUMOR_LABELS = {
    "glioma": "Glioma",
    "meningioma": "Meningioma",
    "notumor": "No Tumor",
    "pituitary": "Pituitary Tumor",
}

SKIN_CLASSES = ["akiec", "bcc", "bkl", "df", "mel", "nv", "vasc"]
SKIN_LABELS = {
    "akiec": "Actinic Keratoses",
    "bcc": "Basal Cell Carcinoma",
    "bkl": "Benign Keratosis",
    "df": "Dermatofibroma",
    "mel": "Melanoma",
    "nv": "Melanocytic Nevi",
    "vasc": "Vascular Lesion",
}

CHEST_XRAY_CLASSES = ["NORMAL", "PNEUMONIA"]
CHEST_XRAY_LABELS = {"NORMAL": "Normal", "PNEUMONIA": "Pneumonia"}

MODEL_SPECS = {
    "ResNet50": {
        "display_name": "Brain MRI classifier A",
        "dataset": "Brain Tumor MRI",
        "classes": BRAIN_TUMOR_CLASSES,
        "checkpoint": "ResNet50_brain_tumor_best.pt",
        "architecture": "ResNet50",
    },
    "VGG16": {
        "display_name": "Brain MRI classifier B",
        "dataset": "Brain Tumor MRI",
        "classes": BRAIN_TUMOR_CLASSES,
        "checkpoint": "VGG16_brain_tumor_best.pt",
        "architecture": "VGG16",
    },
    "CustomCNN": {
        "display_name": "Brain MRI classifier C",
        "dataset": "Brain Tumor MRI",
        "classes": BRAIN_TUMOR_CLASSES,
        "checkpoint": "CustomCNN_brain_tumor_best.pt",
        "architecture": "CustomCNN",
    },
    "ChestXRayResNet50": {
        "display_name": "Chest X-ray classifier",
        "dataset": "Chest X-ray",
        "classes": CHEST_XRAY_CLASSES,
        "checkpoint": "ChestXRayResNet50_chest_xray_best.pt",
        "architecture": "ResNet50",
    },
}

DISCLAIMER = (
    "RESEARCH AND EDUCATION ONLY. This AI prediction is not a clinical diagnosis "
    "and must not be used for medical decision-making. AI confidence does not equal "
    "diagnostic certainty. Always consult a qualified healthcare professional. "
    "This system has not been clinically validated and may produce false positives "
    "and false negatives."
)

# ─── Preprocessing ───────────────────────────────────────────────────────────
def get_inference_transform(image_size: int = 224) -> transforms.Compose:
    return transforms.Compose([
        transforms.Resize((image_size, image_size)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406],
                             std=[0.229, 0.224, 0.225]),
    ])


# ─── Custom CNN definition (must match training) ──────────────────────────────
class CustomCNN(nn.Module):
    def __init__(self, num_classes: int):
        super().__init__()
        self.features = nn.Sequential(
            # Block 1
            nn.Conv2d(3, 32, 3, padding=1), nn.BatchNorm2d(32), nn.ReLU(inplace=True),
            nn.Conv2d(32, 32, 3, padding=1), nn.BatchNorm2d(32), nn.ReLU(inplace=True),
            nn.MaxPool2d(2, 2), nn.Dropout2d(0.25),
            # Block 2
            nn.Conv2d(32, 64, 3, padding=1), nn.BatchNorm2d(64), nn.ReLU(inplace=True),
            nn.Conv2d(64, 64, 3, padding=1), nn.BatchNorm2d(64), nn.ReLU(inplace=True),
            nn.MaxPool2d(2, 2), nn.Dropout2d(0.25),
            # Block 3
            nn.Conv2d(64, 128, 3, padding=1), nn.BatchNorm2d(128), nn.ReLU(inplace=True),
            nn.Conv2d(128, 128, 3, padding=1), nn.BatchNorm2d(128), nn.ReLU(inplace=True),
            nn.MaxPool2d(2, 2), nn.Dropout2d(0.25),
            # Block 4
            nn.Conv2d(128, 256, 3, padding=1), nn.BatchNorm2d(256), nn.ReLU(inplace=True),
            nn.AdaptiveAvgPool2d((4, 4)),
        )
        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Linear(256 * 4 * 4, 512), nn.ReLU(inplace=True), nn.Dropout(0.5),
            nn.Linear(512, 256), nn.ReLU(inplace=True), nn.Dropout(0.4),
            nn.Linear(256, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.classifier(self.features(x))


# ─── Grad-CAM ────────────────────────────────────────────────────────────────
class GradCAM:
    def __init__(self, model: nn.Module, target_layer: nn.Module):
        self.model = model
        self.gradients: Optional[torch.Tensor] = None
        self.activations: Optional[torch.Tensor] = None
        self._hooks: list = []

        self._hooks.append(
            target_layer.register_forward_hook(self._save_activation)
        )
        self._hooks.append(
            target_layer.register_full_backward_hook(self._save_gradient)
        )

    def _save_activation(self, _module, _input, output):
        self.activations = output.detach()

    def _save_gradient(self, _module, _grad_input, grad_output):
        self.gradients = grad_output[0].detach()

    def remove(self):
        for h in self._hooks:
            h.remove()

    def generate(self, input_tensor: torch.Tensor, class_idx: int) -> np.ndarray:
        self.model.zero_grad()
        output = self.model(input_tensor)
        output[0, class_idx].backward()

        grads = self.gradients  # (1, C, H, W)
        acts = self.activations  # (1, C, H, W)
        weights = grads.mean(dim=(2, 3), keepdim=True)  # GAP
        cam = (weights * acts).sum(dim=1, keepdim=False).squeeze()  # (H, W)
        cam = torch.clamp(cam, min=0).cpu().numpy()
        cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)
        return cam


def _get_target_layer(model: nn.Module, model_name: str) -> nn.Module:
    if model_name in {"ResNet50", "ChestXRayResNet50"}:
        return model.layer4[-1]
    elif model_name == "VGG16":
        return model.features[-1]
    elif model_name == "CustomCNN":
        # Last conv layer in features
        for m in reversed(list(model.features.children())):
            if isinstance(m, nn.Conv2d):
                return m
    raise ValueError(f"Unknown model: {model_name}")


def _overlay_heatmap(original: Image.Image, cam: np.ndarray) -> Image.Image:
    size = (224, 224)
    base = original.convert("RGB").resize(size)
    cam_resized = Image.fromarray(np.uint8(255 * cam), mode="L").resize(size, Image.Resampling.BILINEAR)
    cam_arr = np.asarray(cam_resized, dtype=np.float32) / 255.0
    base_arr = np.asarray(base, dtype=np.float32)
    red = np.clip(255 * cam_arr, 0, 255)
    blue = np.clip(255 * (1.0 - cam_arr), 0, 255)
    heatmap = np.stack([red, np.zeros_like(red), blue], axis=-1)
    overlay = np.clip(0.6 * base_arr + 0.4 * heatmap, 0, 255).astype(np.uint8)
    return Image.fromarray(overlay)


# ─── Registry ────────────────────────────────────────────────────────────────
class ModelRegistry:
    """Loads task-specific models and serves inference/Grad-CAM."""

    model_names = tuple(MODEL_SPECS)

    def __init__(self):
        self.device = self._resolve_device()
        self._models: dict[str, nn.Module] = {}
        self._metadata: dict[str, dict] = {}
        self._transform = get_inference_transform()
        logger.info(f"ModelRegistry initialized on device: {self.device}")

    def _resolve_device(self) -> torch.device:
        if settings.DEVICE == "cuda" or (settings.DEVICE == "auto" and torch.cuda.is_available()):
            return torch.device("cuda")
        return torch.device("cpu")

    def load_all(self):
        """Load all available model checkpoints."""
        for name, spec in MODEL_SPECS.items():
            self._models.pop(name, None)
            self._metadata.pop(name, None)
            ckpt = settings.CHECKPOINT_DIR / spec["checkpoint"]
            if ckpt.exists():
                self._load_model(name, ckpt)
            else:
                self._metadata.pop(name, None)
                logger.warning(f"Checkpoint not found: {ckpt} — {name} unavailable until trained")

    def _load_model(self, name: str, checkpoint_path: Path):
        try:
            checkpoint = torch.load(checkpoint_path, map_location=self.device)
            spec = MODEL_SPECS[name]
            num_classes = checkpoint.get("num_classes", len(spec["classes"]))
            classes = checkpoint.get("classes", spec["classes"])
            if not isinstance(classes, (list, tuple)) or len(classes) != num_classes:
                raise ValueError(
                    f"Incompatible checkpoint metadata: num_classes={num_classes}, "
                    f"classes={classes}"
                )
            if list(classes) != list(spec["classes"]):
                raise ValueError(
                    f"Incompatible checkpoint classes for {name}: "
                    f"expected {list(spec['classes'])}, found {list(classes)}"
                )
            if num_classes != len(spec["classes"]):
                raise ValueError(
                    f"Checkpoint has {num_classes} outputs; {name} requires "
                    f"{len(spec['classes'])}"
                )
            checkpoint_architecture = checkpoint.get("architecture")
            compatible_architectures = {spec["architecture"]}
            if name == "ChestXRayResNet50":
                compatible_architectures.add(name)
            if checkpoint_architecture and checkpoint_architecture not in compatible_architectures:
                raise ValueError(
                    f"Checkpoint architecture is {checkpoint_architecture}; "
                    f"expected {spec['architecture']}"
                )
            image_size = checkpoint.get("image_size", 224)
            if image_size != 224:
                raise ValueError(f"Checkpoint input size is {image_size}; expected 224")

            model = self._build_model(spec["architecture"], num_classes)
            model.load_state_dict(checkpoint["model_state_dict"])
            model.to(self.device)
            model.eval()
            with torch.inference_mode():
                output = model(torch.zeros(1, 3, image_size, image_size, device=self.device))
            if output.shape != (1, num_classes):
                raise ValueError(
                    f"Checkpoint model returned output shape {tuple(output.shape)}; "
                    f"expected (1, {num_classes})"
                )

            self._models[name] = model
            self._metadata[name] = {
                "name": name,
                "id": str(uuid.uuid4()),
                "display_name": spec["display_name"],
                "description": checkpoint.get("description", ""),
                "status": "ready",
                "accuracy": checkpoint.get("val_accuracy", 0.0),
                "precision": checkpoint.get("val_precision", 0.0),
                "recall": checkpoint.get("val_recall", 0.0),
                "f1_score": checkpoint.get("val_f1", 0.0),
                "roc_auc": checkpoint.get("val_roc_auc", None),
                "training_time_seconds": checkpoint.get("training_time_seconds", None),
                "inference_time_ms": None,
                "model_size_mb": checkpoint_path.stat().st_size / (1024 * 1024),
                "num_parameters": sum(p.numel() for p in model.parameters()),
                "dataset": checkpoint.get("dataset", spec["dataset"]),
                "num_classes": num_classes,
                "classes": classes,
                "created_at": checkpoint.get("created_at", ""),
            }
            logger.info(f"✓ Loaded {name} from {checkpoint_path}")
        except Exception as e:
            self._models.pop(name, None)
            spec = MODEL_SPECS[name]
            checkpoint_path = settings.CHECKPOINT_DIR / spec["checkpoint"]
            reason = f"Checkpoint incompatible or corrupt: {checkpoint_path.name}. {e}"
            self._metadata[name] = {
                "name": name,
                "id": str(uuid.uuid4()),
                "display_name": spec["display_name"],
                "description": reason,
                "status": "unavailable",
                "reason": reason,
                "checkpoint_path": str(checkpoint_path),
                "accuracy": 0.0,
                "precision": 0.0,
                "recall": 0.0,
                "f1_score": 0.0,
                "dataset": spec["dataset"],
                "num_classes": len(spec["classes"]),
                "classes": spec["classes"],
                "created_at": "",
            }
            logger.error(f"Failed to load {name}: {e}")

    def _build_model(self, name: str, num_classes: int) -> nn.Module:
        from torchvision import models as tvm
        if name == "ResNet50":
            m = tvm.resnet50(weights=None)
            m.fc = nn.Sequential(
                nn.Dropout(p=0.4),
                nn.Linear(m.fc.in_features, 512),
                nn.ReLU(inplace=True),
                nn.Dropout(p=0.3),
                nn.Linear(512, num_classes),
            )
        elif name == "VGG16":
            m = tvm.vgg16(weights=None)
            m.classifier = nn.Sequential(
                nn.Linear(25088, 2048),
                nn.ReLU(inplace=True),
                nn.Dropout(p=0.5),
                nn.Linear(2048, 512),
                nn.ReLU(inplace=True),
                nn.Dropout(p=0.4),
                nn.Linear(512, num_classes),
            )
        elif name == "CustomCNN":
            m = CustomCNN(num_classes)
        else:
            raise ValueError(f"Unknown model: {name}")
        return m

    def get_model(self, name: str) -> nn.Module:
        if name not in self._models:
            raise ValueError(f"Model '{name}' is not loaded. Train it first.")
        return self._models[name]

    def get_metadata(self, name: str) -> dict:
        if name not in self._metadata:
            # Return stub for unloaded models
            spec = MODEL_SPECS[name]
            checkpoint_path = settings.CHECKPOINT_DIR / spec["checkpoint"]
            reason = (
                f"Checkpoint missing: {checkpoint_path.name}. "
                f"Train the {spec['dataset']} model and restart the backend."
            )
            return {
                "name": name,
                "id": str(uuid.uuid4()),
                "display_name": spec["display_name"],
                "description": reason,
                "status": "unavailable",
                "reason": reason,
                "checkpoint_path": str(checkpoint_path),
                "accuracy": 0.0, "precision": 0.0, "recall": 0.0, "f1_score": 0.0,
                "dataset": spec["dataset"], "num_classes": len(spec["classes"]), "classes": spec["classes"],
                "created_at": "",
            }
        return self._metadata[name]

    def all_metadata(self) -> list[dict]:
        return [self.get_metadata(name) for name in MODEL_SPECS]

    def is_loaded(self, name: str) -> bool:
        return name in self._models

    def num_loaded(self) -> int:
        return len(self._models)

    def normalize_model_name(self, name: str) -> str | None:
        normalized = name.strip()
        aliases = {
            "brain_mri": "ResNet50",
            "brain-mri": "ResNet50",
            "brain_tumor": "ResNet50",
            "chest_xray": "ChestXRayResNet50",
            "chest-xray": "ChestXRayResNet50",
            "ChestXRay": "ChestXRayResNet50",
        }
        normalized = aliases.get(normalized, normalized)
        return normalized if normalized in MODEL_SPECS else None

    @torch.no_grad()
    def predict(
        self,
        name: str,
        image: Image.Image,
        generate_gradcam: bool = True,
    ) -> dict:
        model = self.get_model(name)
        meta = self._metadata[name]
        classes = meta["classes"]
        dataset = meta["dataset"]

        # Preprocess
        tensor = self._transform(image.convert("RGB")).unsqueeze(0).to(self.device)

        # Inference
        t0 = time.perf_counter()
        logits = model(tensor)
        inference_ms = (time.perf_counter() - t0) * 1000

        probs = torch.softmax(logits, dim=1).squeeze().cpu().numpy()
        pred_idx = int(probs.argmax())
        pred_class = classes[pred_idx]

        if "Brain Tumor" in dataset:
            label_map = BRAIN_TUMOR_LABELS
        elif "Chest X-ray" in dataset:
            label_map = CHEST_XRAY_LABELS
        else:
            label_map = SKIN_LABELS
        pred_label = label_map.get(pred_class, pred_class)

        result = {
            "model_name": name,
            "predicted_class": pred_class,
            "predicted_label": pred_label,
            "confidence": float(probs[pred_idx]),
            "probabilities": {c: float(p) for c, p in zip(classes, probs)},
            "inference_time_ms": inference_ms,
            "dataset": dataset,
            "disclaimer": DISCLAIMER,
        }

        # Grad-CAM (re-enable grad)
        if generate_gradcam and name in self._models:
            try:
                grad_path = self._run_gradcam(name, model, image, pred_idx)
                result["gradcam_path"] = grad_path
                result["gradcam_status"] = "ready"
            except Exception as e:
                logger.warning(f"Grad-CAM failed for {name}: {e}")
                result["gradcam_status"] = "unavailable"
                result["gradcam_message"] = "Grad-CAM could not be generated for this image."
        else:
            result["gradcam_status"] = "unavailable"
            result["gradcam_message"] = "Grad-CAM is unavailable for this model."

        return result

    def _run_gradcam(self, name: str, model: nn.Module, image: Image.Image, class_idx: int) -> str:
        was_training = model.training
        model.eval()
        target_layer = _get_target_layer(model, name)
        gcam = GradCAM(model, target_layer)
        try:
            tensor = self._transform(image.convert("RGB")).unsqueeze(0).to(self.device)
            tensor.requires_grad_(True)
            # predict() is decorated with torch.no_grad(); Grad-CAM needs gradients.
            with torch.enable_grad():
                cam = gcam.generate(tensor, class_idx)
        finally:
            gcam.remove()
            model.train(was_training)

        overlay = _overlay_heatmap(image, cam)
        out_id = str(uuid.uuid4())
        out_path = settings.GRADCAM_OUTPUT_DIR / f"{out_id}.jpg"
        overlay.save(out_path, quality=90)
        return str(out_path)


# Global singleton
registry = ModelRegistry()
