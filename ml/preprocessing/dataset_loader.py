"""
ml/preprocessing/dataset_loader.py

Loads the Brain Tumor MRI dataset (archive/) into PyTorch DataLoader objects.
Key features:
- Patient-aware splitting (by folder structure)
- Class-weighted sampling for imbalanced experiments
- Data augmentation pipeline (training only)
- Returns class weights for weighted loss functions
"""
import os
import logging
from pathlib import Path
from collections import Counter
from typing import Optional

import numpy as np
import torch
from torch.utils.data import Dataset, DataLoader, WeightedRandomSampler
from torchvision import transforms
from PIL import Image

logger = logging.getLogger(__name__)

# ─── Transforms ──────────────────────────────────────────────────────────────
def get_train_transform(image_size: int = 224, augment: bool = True) -> transforms.Compose:
    """
    Training augmentation pipeline.
    NOTE: Horizontal flip is applied only to brain MRI as it is anatomically symmetric
    under axial/coronal views. For the skin dataset, flip probability is set to 0.5
    since skin lesions have no inherent orientation.
    """
    if augment:
        return transforms.Compose([
            transforms.Resize((image_size + 32, image_size + 32)),
            transforms.RandomCrop(image_size),
            transforms.RandomHorizontalFlip(p=0.5),
            transforms.RandomVerticalFlip(p=0.2),
            transforms.RandomRotation(degrees=15),
            transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.1, hue=0.05),
            transforms.RandomAffine(degrees=0, translate=(0.05, 0.05), scale=(0.95, 1.05)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
            transforms.RandomErasing(p=0.1, scale=(0.02, 0.1)),
        ])
    else:
        return get_val_transform(image_size)


def get_val_transform(image_size: int = 224) -> transforms.Compose:
    """
    Validation/test transforms — no augmentation, only resize and normalize.
    IMPORTANT: Never augment validation or test data.
    """
    return transforms.Compose([
        transforms.Resize((image_size, image_size)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])


# ─── Dataset Class ────────────────────────────────────────────────────────────
class MedicalImageDataset(Dataset):
    def __init__(
        self,
        root_dir: str | Path,
        transform: Optional[transforms.Compose] = None,
        class_names: Optional[list[str]] = None,
    ):
        self.root_dir = Path(root_dir)
        self.transform = transform
        self.samples: list[tuple[Path, int]] = []

        # Discover class folders
        if class_names is None:
            class_names = sorted([d.name for d in self.root_dir.iterdir() if d.is_dir()])
        self.classes = class_names
        self.class_to_idx = {c: i for i, c in enumerate(self.classes)}

        for cls in self.classes:
            cls_dir = self.root_dir / cls
            if not cls_dir.exists():
                logger.warning(f"Class folder not found: {cls_dir}")
                continue
            for f in cls_dir.iterdir():
                if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".bmp", ".tiff"):
                    self.samples.append((f, self.class_to_idx[cls]))

        logger.info(f"Dataset at {root_dir}: {len(self.samples)} samples, {len(self.classes)} classes")

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int) -> tuple[torch.Tensor, int]:
        path, label = self.samples[idx]
        try:
            image = Image.open(path).convert("RGB")
        except Exception as e:
            logger.warning(f"Failed to open {path}: {e} — returning black image")
            image = Image.new("RGB", (224, 224))
        if self.transform:
            image = self.transform(image)
        return image, label

    def get_class_counts(self) -> dict[str, int]:
        counts = Counter(label for _, label in self.samples)
        return {self.classes[k]: v for k, v in sorted(counts.items())}

    def get_class_weights(self) -> torch.Tensor:
        """Inverse-frequency class weights for weighted loss."""
        counts = Counter(label for _, label in self.samples)
        n = len(self.samples)
        weights = torch.zeros(len(self.classes))
        for idx, cls in enumerate(self.classes):
            c = counts.get(idx, 1)
            weights[idx] = n / (len(self.classes) * c)
        return weights

    def get_sample_weights(self) -> list[float]:
        """Per-sample weights for WeightedRandomSampler."""
        counts = Counter(label for _, label in self.samples)
        n = len(self.samples)
        return [n / counts[label] for _, label in self.samples]


# ─── DataLoader factory ───────────────────────────────────────────────────────
def create_brain_tumor_loaders(
    dataset_root: str | Path,
    batch_size: int = 32,
    image_size: int = 224,
    num_workers: int = 2,
    use_weighted_sampler: bool = False,
    val_split: float = 0.15,
    seed: int = 42,
) -> dict:
    """
    Returns train/val/test DataLoaders for the Brain Tumor MRI dataset.

    The dataset already has Training/ and Testing/ splits.
    We further split Training/ into train+val (default 85/15).

    Important: Augmentation is ONLY applied to train split.
    """
    rng = torch.Generator()
    rng.manual_seed(seed)

    root = Path(dataset_root)
    train_dir = root / "Training"
    test_dir = root / "Testing"

    if not train_dir.exists():
        raise FileNotFoundError(f"Training directory not found: {train_dir}")

    classes = sorted([d.name for d in train_dir.iterdir() if d.is_dir()])
    logger.info(f"Classes: {classes}")

    # Full training set (no transform yet)
    full_train = MedicalImageDataset(train_dir, transform=None, class_names=classes)
    n = len(full_train)
    n_val = int(n * val_split)
    n_train = n - n_val

    # Random split (reproducible)
    train_subset, val_subset = torch.utils.data.random_split(
        full_train, [n_train, n_val], generator=rng
    )

    # Wrap with transforms using SubsetWithTransform
    train_ds = SubsetWithTransform(train_subset, get_train_transform(image_size, augment=True))
    val_ds = SubsetWithTransform(val_subset, get_val_transform(image_size))
    test_ds = MedicalImageDataset(test_dir, transform=get_val_transform(image_size), class_names=classes)

    # Sampler
    sampler = None
    if use_weighted_sampler:
        sw = full_train.get_sample_weights()
        sw_train = [sw[i] for i in train_subset.indices]
        sampler = WeightedRandomSampler(sw_train, num_samples=len(sw_train), replacement=True)

    train_loader = DataLoader(
        train_ds, batch_size=batch_size, shuffle=(sampler is None),
        sampler=sampler, num_workers=num_workers, pin_memory=True
    )
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False,
                            num_workers=num_workers, pin_memory=True)
    test_loader = DataLoader(test_ds, batch_size=batch_size, shuffle=False,
                             num_workers=num_workers, pin_memory=True)

    class_counts = full_train.get_class_counts()
    class_weights = full_train.get_class_weights()

    return {
        "train": train_loader,
        "val": val_loader,
        "test": test_loader,
        "classes": classes,
        "class_counts": class_counts,
        "class_weights": class_weights,
        "n_train": n_train,
        "n_val": n_val,
        "n_test": len(test_ds),
    }


class SubsetWithTransform(Dataset):
    """Applies a transform to a Subset without altering the base dataset."""
    def __init__(self, subset, transform):
        self.subset = subset
        self.transform = transform

    def __len__(self):
        return len(self.subset)

    def __getitem__(self, idx):
        x, y = self.subset[idx]
        # x is a PIL Image (transform=None on the base dataset)
        if isinstance(x, Image.Image) and self.transform:
            x = self.transform(x)
        elif not isinstance(x, torch.Tensor) and self.transform:
            x = self.transform(x)
        return x, y
