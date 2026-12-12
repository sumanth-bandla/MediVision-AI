"""
ml/evaluation/evaluate_all.py

After training, run full evaluation on the test set for all three models.
Generates:
  - Confusion matrix plots
  - Per-class precision / recall / F1
  - ROC curves (one-vs-rest)
  - JSON summary saved to ml/checkpoints/eval_results.json
  - Matplotlib figures saved to ml/evaluation/figures/

Usage:
    python ml/evaluation/evaluate_all.py
"""
from __future__ import annotations
import sys
import os
import json
import logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import numpy as np
import torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from sklearn.metrics import (
    confusion_matrix, classification_report,
    roc_curve, auc, precision_recall_curve
)
from sklearn.preprocessing import label_binarize

logging.basicConfig(level=logging.INFO, format="%(levelname)s — %(message)s")
logger = logging.getLogger(__name__)

FIGURES_DIR = Path(__file__).parent / "figures"
FIGURES_DIR.mkdir(parents=True, exist_ok=True)

# Dark theme
plt.style.use("dark_background")
NAVY = "#030d1c"
ELECTRIC = "#0ea5e9"
COLORS = ["#0ea5e9", "#a855f7", "#10b981", "#f59e0b", "#ef4444", "#f97316", "#84cc16"]


def plot_confusion_matrix(cm: np.ndarray, classes: list[str], model_name: str):
    fig, ax = plt.subplots(figsize=(8, 6))
    fig.patch.set_facecolor(NAVY)
    ax.set_facecolor(NAVY)

    im = ax.imshow(cm, interpolation="nearest", cmap="Blues")
    cbar = fig.colorbar(im, ax=ax)
    cbar.ax.yaxis.set_tick_params(color="white")
    plt.setp(cbar.ax.yaxis.get_ticklabels(), color="white")

    ax.set(
        xticks=range(len(classes)), yticks=range(len(classes)),
        xticklabels=classes, yticklabels=classes,
        xlabel="Predicted Label", ylabel="True Label",
        title=f"Confusion Matrix — {model_name}",
    )
    ax.xaxis.label.set_color("white")
    ax.yaxis.label.set_color("white")
    ax.title.set_color(ELECTRIC)
    plt.setp(ax.xaxis.get_ticklabels(), rotation=30, ha="right", color="white")
    plt.setp(ax.yaxis.get_ticklabels(), color="white")

    thresh = cm.max() / 2.0
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(j, i, str(cm[i, j]),
                    ha="center", va="center",
                    color="white" if cm[i, j] < thresh else "black",
                    fontsize=10)

    fig.tight_layout()
    out = FIGURES_DIR / f"{model_name}_confusion_matrix.png"
    fig.savefig(out, dpi=150, bbox_inches="tight", facecolor=NAVY)
    plt.close(fig)
    logger.info(f"Saved confusion matrix: {out}")
    return str(out)


def plot_roc_curves(y_true_bin: np.ndarray, y_probs: np.ndarray,
                    classes: list[str], model_name: str):
    fig, ax = plt.subplots(figsize=(8, 6))
    fig.patch.set_facecolor(NAVY)
    ax.set_facecolor(NAVY)
    ax.grid(color="#1e3a5f", linestyle="--", linewidth=0.5)

    for i, (cls, color) in enumerate(zip(classes, COLORS)):
        fpr, tpr, _ = roc_curve(y_true_bin[:, i], y_probs[:, i])
        roc_auc_val = auc(fpr, tpr)
        ax.plot(fpr, tpr, color=color, lw=2, label=f"{cls} (AUC={roc_auc_val:.3f})")

    ax.plot([0, 1], [0, 1], "w--", lw=1, label="Chance")
    ax.set(xlim=[0, 1], ylim=[0, 1.05],
           xlabel="False Positive Rate", ylabel="True Positive Rate",
           title=f"ROC Curves (One-vs-Rest) — {model_name}")
    ax.xaxis.label.set_color("white")
    ax.yaxis.label.set_color("white")
    ax.title.set_color(ELECTRIC)
    plt.setp(ax.xaxis.get_ticklabels(), color="white")
    plt.setp(ax.yaxis.get_ticklabels(), color="white")
    legend = ax.legend(loc="lower right", facecolor="#0a1a38", edgecolor="#1e3a5f")
    for text in legend.get_texts():
        text.set_color("white")

    fig.tight_layout()
    out = FIGURES_DIR / f"{model_name}_roc_curves.png"
    fig.savefig(out, dpi=150, bbox_inches="tight", facecolor=NAVY)
    plt.close(fig)
    logger.info(f"Saved ROC curves: {out}")
    return str(out)


def plot_training_history(history: list[dict], model_name: str):
    if not history:
        return
    epochs = [h["epoch"] for h in history]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
    fig.patch.set_facecolor(NAVY)

    for ax in (ax1, ax2):
        ax.set_facecolor(NAVY)
        ax.grid(color="#1e3a5f", linestyle="--", linewidth=0.5)
        plt.setp(ax.xaxis.get_ticklabels(), color="white")
        plt.setp(ax.yaxis.get_ticklabels(), color="white")

    # Accuracy
    ax1.plot(epochs, [h["train_accuracy"] for h in history], color=ELECTRIC, lw=2, label="Train Acc")
    ax1.plot(epochs, [h["val_accuracy"] for h in history], color="#a855f7", lw=2, linestyle="--", label="Val Acc")
    ax1.set(xlabel="Epoch", ylabel="Accuracy", title=f"Accuracy — {model_name}")
    ax1.title.set_color(ELECTRIC)
    ax1.xaxis.label.set_color("white"); ax1.yaxis.label.set_color("white")
    _legend_dark(ax1)

    # Loss
    ax2.plot(epochs, [h["train_loss"] for h in history], color="#ef4444", lw=2, label="Train Loss")
    ax2.plot(epochs, [h["val_loss"] for h in history], color="#f97316", lw=2, linestyle="--", label="Val Loss")
    ax2.set(xlabel="Epoch", ylabel="Loss", title=f"Loss — {model_name}")
    ax2.title.set_color(ELECTRIC)
    ax2.xaxis.label.set_color("white"); ax2.yaxis.label.set_color("white")
    _legend_dark(ax2)

    fig.tight_layout()
    out = FIGURES_DIR / f"{model_name}_training_curves.png"
    fig.savefig(out, dpi=150, bbox_inches="tight", facecolor=NAVY)
    plt.close(fig)
    logger.info(f"Saved training curves: {out}")


def _legend_dark(ax):
    legend = ax.legend(facecolor="#0a1a38", edgecolor="#1e3a5f")
    for text in legend.get_texts():
        text.set_color("white")


@torch.no_grad()
def evaluate_model_on_test(model_name: str, checkpoint_dir: Path, test_loader, device: torch.device) -> dict:
    from ml.training.models import build_resnet50, build_vgg16, build_custom_cnn

    ckpt_path = checkpoint_dir / f"{model_name}_brain_tumor_best.pt"
    if not ckpt_path.exists():
        logger.warning(f"Checkpoint not found: {ckpt_path} — skipping {model_name}")
        return {}

    ckpt = torch.load(ckpt_path, map_location=device)
    num_classes = ckpt.get("num_classes", 4)
    classes = ckpt.get("classes", ["glioma", "meningioma", "notumor", "pituitary"])

    # The checkpoint already contains trained weights; don't download ImageNet
    # weights again just to recreate the model structure for evaluation.
    builders = {
        "ResNet50": lambda: build_resnet50(num_classes, pretrained=False),
        "VGG16": lambda: build_vgg16(num_classes, pretrained=False),
        "CustomCNN": lambda: build_custom_cnn(num_classes),
    }
    model = builders[model_name]()
    model.load_state_dict(ckpt["model_state_dict"])
    model.to(device).eval()

    all_probs, all_preds, all_labels = [], [], []
    for images, labels in test_loader:
        images = images.to(device)
        logits = model(images)
        probs = torch.softmax(logits, dim=1).cpu().numpy()
        all_probs.append(probs)
        all_preds.extend(probs.argmax(axis=1).tolist())
        all_labels.extend(labels.numpy().tolist())

    all_probs_arr = np.concatenate(all_probs, axis=0)
    all_labels_arr = np.array(all_labels)
    all_preds_arr = np.array(all_preds)

    report = classification_report(all_labels_arr, all_preds_arr,
                                   target_names=classes, output_dict=True, zero_division=0)
    cm = confusion_matrix(all_labels_arr, all_preds_arr)
    y_bin = label_binarize(all_labels_arr, classes=list(range(num_classes)))

    # Plots
    plot_confusion_matrix(cm, classes, model_name)
    plot_roc_curves(y_bin, all_probs_arr, classes, model_name)

    # Training history
    history_path = checkpoint_dir / f"{model_name}_history.json"
    if history_path.exists():
        with open(history_path) as f:
            hist = json.load(f)
        plot_training_history(hist, model_name)

    logger.info(f"\n{model_name} Classification Report:\n{classification_report(all_labels_arr, all_preds_arr, target_names=classes, zero_division=0)}")

    return {
        "model_name": model_name,
        "accuracy": report["accuracy"],
        "macro_precision": report["macro avg"]["precision"],
        "macro_recall": report["macro avg"]["recall"],
        "macro_f1": report["macro avg"]["f1-score"],
        "per_class": {c: report[c] for c in classes},
        "confusion_matrix": cm.tolist(),
    }


def main():
    root = Path(__file__).parent.parent.parent
    dataset_root = Path(os.environ.get("DATASET_ROOT", str(root.parent / "archive")))
    checkpoint_dir = Path(os.environ.get("CHECKPOINT_DIR", str(root / "ml" / "checkpoints")))

    if not dataset_root.exists():
        logger.error(f"Dataset not found: {dataset_root}")
        sys.exit(1)

    from ml.preprocessing.dataset_loader import create_brain_tumor_loaders
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    logger.info(f"Device: {device}")

    loaders = create_brain_tumor_loaders(
        dataset_root, batch_size=32, image_size=224,
        num_workers=0 if sys.platform == "win32" else 4, seed=42
    )

    all_results = {}
    for model_name in ["ResNet50", "VGG16", "CustomCNN"]:
        logger.info(f"\n{'='*50}\nEvaluating {model_name}…")
        result = evaluate_model_on_test(model_name, checkpoint_dir, loaders["test"], device)
        if result:
            all_results[model_name] = result

    # Save summary
    out_path = checkpoint_dir / "eval_results.json"
    with open(out_path, "w") as f:
        json.dump(all_results, f, indent=2)
    logger.info(f"\nEvaluation complete. Results: {out_path}")
    logger.info(f"Figures saved to: {FIGURES_DIR}")

    # Print comparison table
    print(f"\n{'Model':<14}{'Accuracy':>10}{'Precision':>12}{'Recall':>10}{'F1':>10}")
    print("-" * 56)
    for name, r in all_results.items():
        print(f"{name:<14}{r['accuracy']:>10.4f}{r['macro_precision']:>12.4f}"
              f"{r['macro_recall']:>10.4f}{r['macro_f1']:>10.4f}")


if __name__ == "__main__":
    main()
