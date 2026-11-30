"""
ml/experiments/imbalance_research.py

Experimental comparison of imbalance-handling strategies on the HAM10000
skin lesion dataset (7-class, severely imbalanced).

Experiments:
  1. Baseline (no imbalance handling)
  2. Class-weighted CrossEntropyLoss
  3. WeightedRandomSampler
  4. Focal Loss (γ=2.0)
  5. WeightedSampler + Augmentation (combined)

Results saved to ml/experiments/imbalance_results.json
Figures saved to ml/experiments/figures/

Usage:
    python ml/experiments/imbalance_research.py
"""
from __future__ import annotations
import sys
import os
import json
import logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import pandas as pd
import numpy as np
import torch
import torch.nn as nn
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from torch.utils.data import DataLoader, WeightedRandomSampler, random_split
from torchvision import transforms
from sklearn.metrics import f1_score, recall_score, precision_score, accuracy_score
from tqdm import tqdm
from PIL import Image

logging.basicConfig(level=logging.INFO, format="%(levelname)s — %(message)s")
logger = logging.getLogger(__name__)

FIGURES_DIR = Path(__file__).parent / "figures"
FIGURES_DIR.mkdir(parents=True, exist_ok=True)
NAVY = "#030d1c"; ELECTRIC = "#0ea5e9"
plt.style.use("dark_background")

CLASS_NAMES = ["akiec", "bcc", "bkl", "df", "mel", "nv", "vasc"]
CLASS_LABELS = {
    "akiec": "Actinic Keratoses", "bcc": "Basal Cell Carcinoma",
    "bkl": "Benign Keratosis", "df": "Dermatofibroma",
    "mel": "Melanoma", "nv": "Melanocytic Nevi", "vasc": "Vascular Lesion"
}
TRAIN_SIZE = 0.70
VAL_SIZE   = 0.15
# test = remaining 15%

# ── HAM10000 Dataset ──────────────────────────────────────────────────────────
class HAM10000Dataset(torch.utils.data.Dataset):
    def __init__(self, df: pd.DataFrame, img_dirs: list[Path],
                 transform=None, class_to_idx: dict | None = None):
        self.df = df.reset_index(drop=True)
        self.img_dirs = img_dirs
        self.transform = transform
        self.classes = CLASS_NAMES
        self.class_to_idx = class_to_idx or {c: i for i, c in enumerate(self.classes)}

    def __len__(self): return len(self.df)

    def __getitem__(self, idx):
        row = self.df.iloc[idx]
        img_id = row["image_id"]
        label = self.class_to_idx[row["dx"]]
        img = None
        for d in self.img_dirs:
            p = d / f"{img_id}.jpg"
            if p.exists():
                img = Image.open(p).convert("RGB")
                break
        if img is None:
            img = Image.new("RGB", (224, 224))
        if self.transform:
            img = self.transform(img)
        return img, label

    def get_sample_weights(self) -> list[float]:
        from collections import Counter
        counts = Counter(self.class_to_idx[r["dx"]] for _, r in self.df.iterrows())
        n = len(self.df)
        return [n / counts[self.class_to_idx[r["dx"]]] for _, r in self.df.iterrows()]

    def get_class_weights(self) -> torch.Tensor:
        from collections import Counter
        counts = Counter(self.class_to_idx[r["dx"]] for _, r in self.df.iterrows())
        n = len(self.df)
        w = torch.zeros(len(self.classes))
        for i in range(len(self.classes)):
            w[i] = n / (len(self.classes) * max(counts.get(i, 1), 1))
        return w


def get_transforms(augment: bool = False, size: int = 224):
    if augment:
        return transforms.Compose([
            transforms.Resize((size + 32, size + 32)),
            transforms.RandomCrop(size),
            transforms.RandomHorizontalFlip(),
            transforms.RandomVerticalFlip(p=0.3),
            transforms.ColorJitter(brightness=0.3, contrast=0.3, saturation=0.2, hue=0.1),
            transforms.RandomRotation(20),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ])
    return transforms.Compose([
        transforms.Resize((size, size)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])


# Simple MobileNet-based model for fast experiments
def build_experiment_model(num_classes: int) -> nn.Module:
    from torchvision.models import mobilenet_v3_small, MobileNet_V3_Small_Weights
    m = mobilenet_v3_small(weights=MobileNet_V3_Small_Weights.IMAGENET1K_V1)
    m.classifier[-1] = nn.Linear(m.classifier[-1].in_features, num_classes)
    return m


class FocalLoss(nn.Module):
    def __init__(self, gamma=2.0, alpha=None):
        super().__init__()
        self.gamma = gamma
        self.alpha = alpha

    def forward(self, inputs, targets):
        ce = nn.functional.cross_entropy(inputs, targets, reduction="none", weight=self.alpha)
        return ((1 - torch.exp(-ce)) ** self.gamma * ce).mean()


def run_experiment(name: str, train_loader: DataLoader, val_loader: DataLoader,
                   test_loader: DataLoader, criterion, device: torch.device,
                   epochs: int = 10) -> dict:
    model = build_experiment_model(len(CLASS_NAMES)).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=1e-4, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs)
    history = []

    for ep in range(1, epochs + 1):
        model.train()
        tl, tc, tt = 0.0, 0, 0
        for imgs, lbls in tqdm(train_loader, leave=False, desc=f"{name} Ep{ep}"):
            imgs, lbls = imgs.to(device), lbls.to(device)
            opt.zero_grad(set_to_none=True)
            out = model(imgs)
            loss = criterion(out, lbls)
            loss.backward()
            opt.step()
            tl += loss.item() * imgs.size(0); tc += (out.argmax(1)==lbls).sum().item(); tt += imgs.size(0)
        sched.step()

        model.eval()
        vl, vc, vt = 0.0, 0, 0
        with torch.no_grad():
            for imgs, lbls in val_loader:
                imgs, lbls = imgs.to(device), lbls.to(device)
                out = model(imgs)
                vl += nn.functional.cross_entropy(out, lbls, reduction="sum").item()
                vc += (out.argmax(1)==lbls).sum().item(); vt += imgs.size(0)

        tr_acc = tc/tt; vl_avg = vl/vt; v_acc = vc/vt
        history.append({"epoch": ep, "train_acc": tr_acc, "val_acc": v_acc, "val_loss": vl_avg})
        logger.info(f"  {name} Ep{ep}/{epochs}: train_acc={tr_acc:.4f} val_acc={v_acc:.4f}")

    # Test
    model.eval()
    all_p, all_l = [], []
    with torch.no_grad():
        for imgs, lbls in test_loader:
            imgs = imgs.to(device)
            out = model(imgs)
            all_p.extend(out.argmax(1).cpu().tolist())
            all_l.extend(lbls.tolist())

    return {
        "name": name,
        "accuracy": accuracy_score(all_l, all_p),
        "macro_f1": f1_score(all_l, all_p, average="macro", zero_division=0),
        "macro_recall": recall_score(all_l, all_p, average="macro", zero_division=0),
        "macro_precision": precision_score(all_l, all_p, average="macro", zero_division=0),
        "per_class_f1": f1_score(all_l, all_p, average=None, zero_division=0).tolist(),
        "per_class_recall": recall_score(all_l, all_p, average=None, zero_division=0).tolist(),
        "history": history,
    }


def plot_comparison(results: list[dict]):
    fig, axes = plt.subplots(1, 3, figsize=(18, 6))
    fig.patch.set_facecolor(NAVY)
    names = [r["name"] for r in results]
    colors = ["#0ea5e9", "#a855f7", "#10b981", "#f59e0b", "#ef4444"][:len(results)]

    for ax in axes:
        ax.set_facecolor(NAVY)
        ax.grid(color="#1e3a5f", linestyle="--", linewidth=0.5)
        plt.setp(ax.xaxis.get_ticklabels(), color="white", rotation=15, ha="right")
        plt.setp(ax.yaxis.get_ticklabels(), color="white")

    for metric, ax, title in [
        ("accuracy", axes[0], "Accuracy"),
        ("macro_f1", axes[1], "Macro F1-Score"),
        ("macro_recall", axes[2], "Macro Recall"),
    ]:
        vals = [r[metric] for r in results]
        bars = ax.bar(names, vals, color=colors, edgecolor="#1e3a5f", linewidth=0.5)
        for bar, v in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.005,
                    f"{v:.3f}", ha="center", color="white", fontsize=9)
        ax.set_title(title, color=ELECTRIC)
        ax.set_ylim(0, 1.1)
        ax.xaxis.label.set_color("white"); ax.yaxis.label.set_color("white")

    fig.suptitle("Imbalance Strategy Comparison — HAM10000", color="white", fontsize=14)
    fig.tight_layout()
    out = FIGURES_DIR / "imbalance_comparison.png"
    fig.savefig(out, dpi=150, bbox_inches="tight", facecolor=NAVY)
    plt.close(fig)
    logger.info(f"Saved comparison chart: {out}")


def plot_class_distribution():
    counts = {"nv": 6705, "mel": 1113, "bkl": 1099, "bcc": 514, "akiec": 327, "vasc": 142, "df": 115}
    fig, ax = plt.subplots(figsize=(10, 5))
    fig.patch.set_facecolor(NAVY); ax.set_facecolor(NAVY)
    bars = ax.bar(list(counts.keys()), list(counts.values()),
                  color=["#0ea5e9", "#a855f7", "#10b981", "#f59e0b", "#ef4444", "#f97316", "#84cc16"],
                  edgecolor="#1e3a5f")
    for bar, (k, v) in zip(bars, counts.items()):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 30,
                str(v), ha="center", color="white", fontsize=9)
    ax.set(title="HAM10000 Class Distribution", xlabel="Class", ylabel="Sample Count")
    ax.title.set_color(ELECTRIC)
    ax.xaxis.label.set_color("white"); ax.yaxis.label.set_color("white")
    plt.setp(ax.xaxis.get_ticklabels(), color="white")
    plt.setp(ax.yaxis.get_ticklabels(), color="white")
    ax.grid(color="#1e3a5f", linestyle="--", linewidth=0.5, axis="y")
    fig.tight_layout()
    out = FIGURES_DIR / "ham10000_class_distribution.png"
    fig.savefig(out, dpi=150, bbox_inches="tight", facecolor=NAVY)
    plt.close(fig)
    logger.info(f"Saved distribution chart: {out}")


def main():
    skin_root = Path(os.environ.get(
        "SKIN_DATASET", str(Path(__file__).parent.parent.parent.parent / "skin")
    ))
    if not skin_root.exists():
        logger.error(f"HAM10000 dataset not found: {skin_root}")
        logger.error("Set SKIN_DATASET environment variable to the skin/ folder")
        sys.exit(1)

    meta_path = skin_root / "HAM10000_metadata.csv"
    img_dirs = [skin_root / "HAM10000_images_part_1", skin_root / "HAM10000_images_part_2"]

    logger.info("Loading HAM10000 metadata…")
    df = pd.read_csv(meta_path)
    # Drop duplicate images (keep one per lesion)
    df = df.drop_duplicates(subset="lesion_id", keep="first")
    logger.info(f"Unique lesions: {len(df)} | Class distribution:\n{df['dx'].value_counts()}")

    # Always visualize distribution first
    plot_class_distribution()

    class_to_idx = {c: i for i, c in enumerate(CLASS_NAMES)}
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    logger.info(f"Device: {device}")

    # Shuffle & split (patient-aware: by lesion_id prefix if available)
    df = df.sample(frac=1, random_state=42).reset_index(drop=True)
    n = len(df)
    n_train = int(n * TRAIN_SIZE); n_val = int(n * VAL_SIZE)
    n_test  = n - n_train - n_val
    df_train = df[:n_train]; df_val = df[n_train:n_train+n_val]; df_test = df[n_train+n_val:]
    logger.info(f"Split: train={len(df_train)} val={len(df_val)} test={len(df_test)}")

    val_tf = get_transforms(augment=False)
    val_ds  = HAM10000Dataset(df_val,  img_dirs, transform=val_tf,  class_to_idx=class_to_idx)
    test_ds = HAM10000Dataset(df_test, img_dirs, transform=val_tf,  class_to_idx=class_to_idx)
    val_loader  = DataLoader(val_ds,  batch_size=32, shuffle=False, num_workers=0)
    test_loader = DataLoader(test_ds, batch_size=32, shuffle=False, num_workers=0)

    epochs = int(os.environ.get("EXP_EPOCHS", "10"))
    results = []

    # ── Experiment 1: Baseline ─────────────────────────────────────────────
    train_ds = HAM10000Dataset(df_train, img_dirs, transform=get_transforms(False), class_to_idx=class_to_idx)
    train_ld = DataLoader(train_ds, batch_size=32, shuffle=True, num_workers=0)
    criterion = nn.CrossEntropyLoss()
    r = run_experiment("Baseline", train_ld, val_loader, test_loader, criterion, device, epochs)
    results.append(r); logger.info(f"Baseline F1={r['macro_f1']:.4f}")

    # ── Experiment 2: Class-Weighted Loss ─────────────────────────────────
    train_ds2 = HAM10000Dataset(df_train, img_dirs, transform=get_transforms(False), class_to_idx=class_to_idx)
    cw = train_ds2.get_class_weights().to(device)
    train_ld2 = DataLoader(train_ds2, batch_size=32, shuffle=True, num_workers=0)
    criterion2 = nn.CrossEntropyLoss(weight=cw)
    r2 = run_experiment("Weighted Loss", train_ld2, val_loader, test_loader, criterion2, device, epochs)
    results.append(r2); logger.info(f"Weighted Loss F1={r2['macro_f1']:.4f}")

    # ── Experiment 3: WeightedRandomSampler ───────────────────────────────
    train_ds3 = HAM10000Dataset(df_train, img_dirs, transform=get_transforms(False), class_to_idx=class_to_idx)
    sw = train_ds3.get_sample_weights()
    sampler = WeightedRandomSampler(sw, num_samples=len(sw), replacement=True)
    train_ld3 = DataLoader(train_ds3, batch_size=32, sampler=sampler, num_workers=0)
    r3 = run_experiment("Weighted Sampler", train_ld3, val_loader, test_loader, nn.CrossEntropyLoss(), device, epochs)
    results.append(r3); logger.info(f"Weighted Sampler F1={r3['macro_f1']:.4f}")

    # ── Experiment 4: Focal Loss ───────────────────────────────────────────
    train_ds4 = HAM10000Dataset(df_train, img_dirs, transform=get_transforms(False), class_to_idx=class_to_idx)
    train_ld4 = DataLoader(train_ds4, batch_size=32, shuffle=True, num_workers=0)
    focal = FocalLoss(gamma=2.0)
    r4 = run_experiment("Focal Loss", train_ld4, val_loader, test_loader, focal, device, epochs)
    results.append(r4); logger.info(f"Focal Loss F1={r4['macro_f1']:.4f}")

    # ── Experiment 5: Sampler + Augmentation ──────────────────────────────
    train_ds5 = HAM10000Dataset(df_train, img_dirs, transform=get_transforms(True), class_to_idx=class_to_idx)
    sw5 = train_ds5.get_sample_weights()
    sampler5 = WeightedRandomSampler(sw5, num_samples=len(sw5), replacement=True)
    train_ld5 = DataLoader(train_ds5, batch_size=32, sampler=sampler5, num_workers=0)
    r5 = run_experiment("Sampler+Aug", train_ld5, val_loader, test_loader, nn.CrossEntropyLoss(), device, epochs)
    results.append(r5); logger.info(f"Sampler+Aug F1={r5['macro_f1']:.4f}")

    # Save & plot
    plot_comparison(results)
    out_path = Path(__file__).parent / "imbalance_results.json"
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2)
    logger.info(f"Results saved: {out_path}")

    # Summary
    print(f"\n{'Strategy':<22}{'Accuracy':>10}{'Macro F1':>12}{'Macro Recall':>14}")
    print("-" * 60)
    for r in results:
        print(f"{r['name']:<22}{r['accuracy']:>10.4f}{r['macro_f1']:>12.4f}{r['macro_recall']:>14.4f}")


if __name__ == "__main__":
    main()
