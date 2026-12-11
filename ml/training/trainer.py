"""
ml/training/trainer.py

Generic training loop for all three models.
Features:
- Cosine annealing LR scheduler
- Early stopping
- Best checkpoint saving
- Full training history (epoch, loss, accuracy)
- Evaluation with scikit-learn metrics
"""
from __future__ import annotations
import json
import time
import logging
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional

import torch
import torch.nn as nn
from torch.utils.data import DataLoader
import numpy as np
from tqdm import tqdm

logger = logging.getLogger(__name__)


class EarlyStopping:
    def __init__(self, patience: int = 10, min_delta: float = 0.0):
        self.patience = patience
        self.min_delta = min_delta
        self.counter = 0
        self.best_loss = float("inf")
        self.should_stop = False

    def __call__(self, val_loss: float) -> bool:
        if val_loss < self.best_loss - self.min_delta:
            self.best_loss = val_loss
            self.counter = 0
        else:
            self.counter += 1
            if self.counter >= self.patience:
                self.should_stop = True
        return self.should_stop


def train_one_epoch(
    model: nn.Module,
    loader: DataLoader,
    optimizer: torch.optim.Optimizer,
    criterion: nn.Module,
    device: torch.device,
    scaler: Optional[torch.cuda.amp.GradScaler] = None,
) -> tuple[float, float]:
    model.train()
    total_loss, correct, total = 0.0, 0, 0

    for images, labels in tqdm(loader, leave=False, desc="Train"):
        images, labels = images.to(device, non_blocking=True), labels.to(device, non_blocking=True)
        optimizer.zero_grad(set_to_none=True)

        if scaler is not None:
            with torch.cuda.amp.autocast():
                logits = model(images)
                loss = criterion(logits, labels)
            scaler.scale(loss).backward()
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            scaler.step(optimizer)
            scaler.update()
        else:
            logits = model(images)
            loss = criterion(logits, labels)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.step()

        total_loss += loss.item() * images.size(0)
        preds = logits.argmax(dim=1)
        correct += (preds == labels).sum().item()
        total += images.size(0)

    return total_loss / total, correct / total


@torch.no_grad()
def evaluate(
    model: nn.Module,
    loader: DataLoader,
    criterion: nn.Module,
    device: torch.device,
    num_classes: int,
) -> dict:
    model.eval()
    total_loss, total = 0.0, 0
    all_preds, all_labels, all_probs = [], [], []

    for images, labels in tqdm(loader, leave=False, desc="Eval"):
        images, labels = images.to(device), labels.to(device)
        logits = model(images)
        loss = criterion(logits, labels)
        total_loss += loss.item() * images.size(0)
        total += images.size(0)

        probs = torch.softmax(logits, dim=1).cpu().numpy()
        preds = probs.argmax(axis=1)
        all_probs.append(probs)
        all_preds.extend(preds.tolist())
        all_labels.extend(labels.cpu().numpy().tolist())

    all_probs_arr = np.concatenate(all_probs, axis=0)
    precision_per_class, recall_per_class, f1_per_class = [], [], []
    for class_idx in range(num_classes):
        tp = sum(
            1 for pred, label in zip(all_preds, all_labels)
            if pred == class_idx and label == class_idx
        )
        fp = sum(
            1 for pred, label in zip(all_preds, all_labels)
            if pred == class_idx and label != class_idx
        )
        fn = sum(
            1 for pred, label in zip(all_preds, all_labels)
            if pred != class_idx and label == class_idx
        )
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
        precision_per_class.append(precision)
        recall_per_class.append(recall)
        f1_per_class.append(f1)
    metrics = {
        "loss": total_loss / total,
        "accuracy": sum(pred == label for pred, label in zip(all_preds, all_labels)) / len(all_labels),
        "precision": float(np.mean(precision_per_class)),
        "recall": float(np.mean(recall_per_class)),
        "f1": float(np.mean(f1_per_class)),
        "roc_auc": None,
    }
    return metrics


def train_model(
    model: nn.Module,
    model_name: str,
    loaders: dict,
    checkpoint_dir: Path,
    num_epochs: int = 50,
    lr: float = 1e-4,
    weight_decay: float = 1e-4,
    patience: int = 12,
    use_amp: bool = True,
    class_weights: Optional[torch.Tensor] = None,
    use_focal_loss: bool = False,
    device: Optional[torch.device] = None,
    description: str = "",
    dataset_slug: str = "brain_tumor",
    dataset_name: str = "Brain Tumor MRI",
    architecture_name: Optional[str] = None,
) -> dict:
    """
    Full training pipeline. Returns best evaluation metrics.
    Saves:
      - {model_name}_{dataset_slug}_best.pt  (best checkpoint)
      - {model_name}_{dataset_slug}_history.json (epoch history)
    """
    if device is None:
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    logger.info(f"Training {model_name} on {device}")

    model = model.to(device)
    num_classes = len(loaders["classes"])

    # Loss function
    if use_focal_loss:
        from ml.training.models import FocalLoss
        alpha = class_weights.to(device) if class_weights is not None else None
        criterion = FocalLoss(gamma=2.0, alpha=alpha)
    else:
        cw = class_weights.to(device) if class_weights is not None else None
        criterion = nn.CrossEntropyLoss(weight=cw)

    # Optimizer + scheduler
    optimizer = torch.optim.AdamW(
        [p for p in model.parameters() if p.requires_grad],
        lr=lr, weight_decay=weight_decay
    )
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=num_epochs, eta_min=1e-6)
    scaler = torch.cuda.amp.GradScaler() if (use_amp and torch.cuda.is_available()) else None
    stopper = EarlyStopping(patience=patience)

    history: list[dict] = []
    best_val_acc = float("-inf")
    best_metrics: dict = {}
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    best_path = checkpoint_dir / f"{model_name}_{dataset_slug}_best.pt"

    t_start = time.time()

    for epoch in range(1, num_epochs + 1):
        train_loss, train_acc = train_one_epoch(model, loaders["train"], optimizer, criterion, device, scaler)
        val_metrics = evaluate(model, loaders["val"], criterion, device, num_classes)
        scheduler.step()

        entry = {
            "epoch": epoch,
            "train_loss": round(train_loss, 5),
            "train_accuracy": round(train_acc, 5),
            "val_loss": round(val_metrics["loss"], 5),
            "val_accuracy": round(val_metrics["accuracy"], 5),
        }
        history.append(entry)

        logger.info(
            f"Epoch {epoch:3d}/{num_epochs} | "
            f"Train: loss={train_loss:.4f} acc={train_acc:.4f} | "
            f"Val: loss={val_metrics['loss']:.4f} acc={val_metrics['accuracy']:.4f}"
        )

        # Save best
        if val_metrics["accuracy"] > best_val_acc:
            best_val_acc = val_metrics["accuracy"]
            best_metrics = val_metrics
            torch.save({
                "model_state_dict": model.state_dict(),
                "epoch": epoch,
                "architecture": architecture_name or model_name,
                "image_size": 224,
                "val_accuracy": val_metrics["accuracy"],
                "val_precision": val_metrics["precision"],
                "val_recall": val_metrics["recall"],
                "val_f1": val_metrics["f1"],
                "val_roc_auc": val_metrics.get("roc_auc"),
                "num_classes": num_classes,
                "classes": loaders["classes"],
                "dataset": dataset_name,
                "training_time_seconds": time.time() - t_start,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "description": description or f"{model_name} trained on {dataset_name}",
            }, best_path)
            logger.info(f"  → Saved best checkpoint (val_acc={best_val_acc:.4f})")

        if stopper(val_metrics["loss"]):
            logger.info(f"Early stopping at epoch {epoch}")
            break

    training_time = time.time() - t_start

    if best_metrics and best_path.exists():
        best_checkpoint = torch.load(best_path, map_location=device)
        model.load_state_dict(best_checkpoint["model_state_dict"])
        model.to(device)
        model.eval()

    # Test evaluation
    test_metrics = evaluate(model, loaders["test"], criterion, device, num_classes)
    logger.info(
        f"\n{'='*50}\n{model_name} Final Test Metrics:\n"
        f"  Accuracy : {test_metrics['accuracy']:.4f}\n"
        f"  F1-Score : {test_metrics['f1']:.4f}\n"
        f"  ROC-AUC  : {test_metrics.get('roc_auc', 'N/A')}\n"
        f"{'='*50}"
    )

    # Save history
    history_filename = (
        f"{model_name}_history.json"
        if dataset_slug == "brain_tumor"
        else f"{model_name}_{dataset_slug}_history.json"
    )
    history_path = checkpoint_dir / history_filename
    with open(history_path, "w") as f:
        json.dump(history, f, indent=2)

    return {
        "model_name": model_name,
        "best_val_metrics": best_metrics,
        "test_metrics": test_metrics,
        "training_time_seconds": training_time,
        "total_epochs": len(history),
        "checkpoint": str(best_path),
    }
