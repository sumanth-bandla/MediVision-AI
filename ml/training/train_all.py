#!/usr/bin/env python3
"""
ml/training/train_all.py

Master training script.
Trains ResNet50, VGG16, and CustomCNN sequentially on the Brain Tumor MRI dataset.

Usage:
  cd medivision-ai
  python ml/training/train_all.py

Options (env vars or CLI):
  DATASET_ROOT   — path to archive/ folder (default: auto-detected)
  CHECKPOINT_DIR — where to save checkpoints (default: ml/checkpoints/)
  EPOCHS         — max epochs per model (default: 50)
  BATCH_SIZE     — batch size (default: 32)
  LR             — learning rate (default: 0.0001)
  USE_FOCAL      — use focal loss for imbalance experiment (0/1, default: 0)
  USE_WEIGHTED   — use weighted sampler (0/1, default: 0)
  MODEL_NAMES    — comma-separated model list (default: all three)
"""
import os
import sys
import json
import random
import logging
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import torch
import numpy as np
logging.basicConfig(level=logging.INFO, format="%(levelname)s — %(message)s")
logger = logging.getLogger(__name__)


def main():
    # ── Config ────────────────────────────────────────────────────────────────
    root = Path(__file__).parent.parent.parent
    dataset_root = Path(os.environ.get(
        "DATASET_ROOT",
        str(root.parent / "archive")  # Points to: New folder/archive
    ))
    checkpoint_dir = Path(os.environ.get("CHECKPOINT_DIR", str(root / "ml" / "checkpoints")))
    epochs = int(os.environ.get("EPOCHS", "50"))
    batch_size = int(os.environ.get("BATCH_SIZE", "32"))
    lr = float(os.environ.get("LR", "0.0001"))
    use_focal = os.environ.get("USE_FOCAL", "0") == "1"
    use_weighted = os.environ.get("USE_WEIGHTED", "0") == "1"
    seed = int(os.environ.get("SEED", "42"))
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    else:
        # Avoid CPU oversubscription on consumer machines during model comparisons.
        torch.set_num_threads(int(os.environ.get("TORCH_NUM_THREADS", min(4, torch.get_num_threads()))))
        torch.set_num_interop_threads(min(2, torch.get_num_interop_threads()))
    selected_models = [name.strip() for name in os.environ.get(
        "MODEL_NAMES", "ResNet50,VGG16,CustomCNN"
    ).split(",") if name.strip()]

    logger.info(f"Dataset: {dataset_root}")
    logger.info(f"Checkpoints: {checkpoint_dir}")
    logger.info(f"Epochs: {epochs} | Batch: {batch_size} | LR: {lr}")
    logger.info(f"Focal Loss: {use_focal} | Weighted Sampler: {use_weighted}")

    if not dataset_root.exists():
        logger.error(f"Dataset not found at {dataset_root}")
        logger.error("Set DATASET_ROOT environment variable to the archive/ folder path")
        sys.exit(1)

    # ── Imports (after sys.path fix) ──────────────────────────────────────────
    from ml.preprocessing.dataset_loader import create_brain_tumor_loaders
    from ml.training.models import build_resnet50, build_vgg16, build_custom_cnn
    from ml.training.trainer import train_model

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    logger.info(f"Device: {device}")

    # ── Data ──────────────────────────────────────────────────────────────────
    logger.info("Loading dataset…")
    loaders = create_brain_tumor_loaders(
        dataset_root=dataset_root,
        batch_size=batch_size,
        image_size=224,
        num_workers=0 if sys.platform == "win32" else 4,
        use_weighted_sampler=use_weighted,
        val_split=0.15,
        seed=seed,
    )

    logger.info(f"Classes: {loaders['classes']}")
    logger.info(f"Train: {loaders['n_train']} | Val: {loaders['n_val']} | Test: {loaders['n_test']}")
    logger.info(f"Class distribution: {loaders['class_counts']}")

    num_classes = len(loaders["classes"])
    class_weights = loaders["class_weights"]

    # ── Train all models ──────────────────────────────────────────────────────
    all_results = {}

    model_factories = {
        "ResNet50": lambda: build_resnet50(num_classes),
        "VGG16": lambda: build_vgg16(num_classes),
        "CustomCNN": lambda: build_custom_cnn(num_classes),
    }
    unknown_models = sorted(set(selected_models) - model_factories.keys())
    if unknown_models:
        raise ValueError(f"Unknown model(s): {', '.join(unknown_models)}")

    for model_name in selected_models:
        logger.info(f"\n{'='*60}")
        logger.info(f"Training {model_name}…")
        model = model_factories[model_name]()

        result = train_model(
            model=model,
            model_name=model_name,
            loaders=loaders,
            checkpoint_dir=checkpoint_dir,
            num_epochs=epochs,
            lr=lr,
            patience=12,
            use_amp=torch.cuda.is_available(),
            class_weights=class_weights if use_weighted else None,
            use_focal_loss=use_focal,
            device=device,
            dataset_slug="brain_tumor",
            dataset_name="Brain Tumor MRI",
        )
        all_results[model_name] = result
        logger.info(f"✓ {model_name} complete — Test Acc: {result['test_metrics']['accuracy']:.4f}")

    # ── Summary ───────────────────────────────────────────────────────────────
    summary_path = checkpoint_dir / "training_summary.json"
    with open(summary_path, "w") as f:
        json.dump(all_results, f, indent=2)
    logger.info(f"\nAll models trained. Summary: {summary_path}")

    print("\n" + "="*60)
    print("TRAINING COMPLETE — SUMMARY")
    print("="*60)
    for name, res in all_results.items():
        tm = res["test_metrics"]
        print(f"{name:12s}: Acc={tm['accuracy']:.4f}  F1={tm['f1']:.4f}  "
              f"ROC-AUC={tm.get('roc_auc', 'N/A')!s:.6}  Time={res['training_time_seconds']:.0f}s")


if __name__ == "__main__":
    main()
