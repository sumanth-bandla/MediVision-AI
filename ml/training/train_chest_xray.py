#!/usr/bin/env python3
"""Train the separate chest X-ray NORMAL/PNEUMONIA classifier."""
import logging
import os
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from ml.preprocessing.dataset_loader import create_chest_xray_loaders
from ml.training.models import build_resnet50
from ml.training.trainer import train_model

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def main() -> None:
    dataset_root = Path(os.environ.get(
        "CHEST_XRAY_DATASET_ROOT",
        str(ROOT / "ml" / "datasets" / "chest_xray_dataset"),
    ))
    checkpoint_dir = Path(os.environ.get("CHECKPOINT_DIR", str(ROOT / "ml" / "checkpoints")))
    epochs = int(os.environ.get("XRAY_EPOCHS", "20"))
    batch_size = int(os.environ.get("XRAY_BATCH_SIZE", "16"))
    pretrained = os.environ.get("PRETRAINED", "1").strip().lower() not in {"0", "false", "no"}

    if not dataset_root.is_dir():
        raise FileNotFoundError(
            f"Chest X-ray dataset not found at {dataset_root}. "
            "Set CHEST_XRAY_DATASET_ROOT to its parent folder."
        )

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    loaders = create_chest_xray_loaders(
        dataset_root,
        batch_size=batch_size,
        num_workers=0 if sys.platform == "win32" else 4,
    )
    logger.info(
        "Training chest X-ray classes %s: %s train, %s validation, %s test images on %s",
        loaders["classes"], loaders["n_train"], loaders["n_val"], loaders["n_test"], device,
    )

    model = build_resnet50(num_classes=len(loaders["classes"]), pretrained=pretrained)
    result = train_model(
        model=model,
        model_name="ChestXRayResNet50",
        loaders=loaders,
        checkpoint_dir=checkpoint_dir,
        num_epochs=epochs,
        lr=1e-4,
        patience=6,
        use_amp=torch.cuda.is_available(),
        class_weights=loaders["class_weights"],
        device=device,
        description="Research classifier trained on the chest X-ray NORMAL/PNEUMONIA dataset",
        dataset_slug="chest_xray",
        dataset_name="Chest X-ray",
        architecture_name="ResNet50",
    )
    logger.info("Training complete. Test metrics: %s", result["test_metrics"])
    logger.info("Checkpoint: %s", result["checkpoint"])


if __name__ == "__main__":
    main()
