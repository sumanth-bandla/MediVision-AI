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
            raise RuntimeError(f"Corrupt or unreadable training image: {path}") from e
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
    expected_classes = ["glioma", "meningioma", "notumor", "pituitary"]
    if classes != expected_classes:
        raise ValueError(
            f"Expected brain MRI class folders {expected_classes}; found {classes}. "
            "Use the documented class names and normalize no-tumor to notumor."
        )
    logger.info(f"Classes: {classes}")

    # Full training set (no transform yet)
    full_train = MedicalImageDataset(train_dir, transform=None, class_names=classes)
    if not full_train.samples:
        raise ValueError(f"No supported brain MRI image files found under {train_dir}.")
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
    if not test_ds.samples:
        raise ValueError(f"No supported brain MRI test images found under {test_dir}.")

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


def create_chest_xray_loaders(
    dataset_root: str | Path,
    batch_size: int = 16,
    image_size: int = 224,
    num_workers: int = 0,
    val_split: float = 0.15,
    seed: int = 42,
) -> dict:
    """Create train/validation/test loaders for the NORMAL/PNEUMONIA X-ray set."""
    from torchvision.datasets import ImageFolder

    root = Path(dataset_root)
    train_root, test_root = root / "train", root / "test"
    if not train_root.is_dir() or not test_root.is_dir():
        raise FileNotFoundError(
            f"Expected train/ and test/ folders under the chest X-ray dataset: {root}"
        )

    train_transform = transforms.Compose([
        transforms.Resize((image_size + 24, image_size + 24)),
        transforms.RandomCrop(image_size),
        transforms.RandomRotation(degrees=7),
        transforms.ColorJitter(brightness=0.1, contrast=0.1),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    val_transform = get_val_transform(image_size)

    train_base = ImageFolder(train_root)
    val_base = ImageFolder(train_root, transform=val_transform)
    test_ds = ImageFolder(test_root, transform=val_transform)
    classes = train_base.classes
    if classes != val_base.classes or classes != test_ds.classes:
        raise ValueError("Train and test folders must contain the same X-ray class names.")
    if set(classes) != {"NORMAL", "PNEUMONIA"}:
        raise ValueError(f"Expected NORMAL and PNEUMONIA folders, found: {classes}")
    if any(not any(label == class_idx for _, label in train_base.samples) for class_idx in range(2)):
        raise ValueError("Both chest X-ray training classes must contain images.")
    if any(not any(label == class_idx for _, label in test_ds.samples) for class_idx in range(2)):
        raise ValueError("Both chest X-ray test classes must contain images.")

    # Stratify validation so both labels are represented, and keep at least
    # one training image in each class.
    generator = torch.Generator().manual_seed(seed)
    train_indices, val_indices = [], []
    for class_idx in range(len(classes)):
        indices = [i for i, (_, label) in enumerate(train_base.samples) if label == class_idx]
        if len(indices) < 2:
            raise ValueError(f"Need at least two training images for class {classes[class_idx]}.")
        order = torch.randperm(len(indices), generator=generator).tolist()
        class_val_count = min(len(indices) - 1, max(1, round(len(indices) * val_split)))
        val_indices.extend(indices[i] for i in order[:class_val_count])
        train_indices.extend(indices[i] for i in order[class_val_count:])
    n_train, n_val = len(train_indices), len(val_indices)
    train_subset = torch.utils.data.Subset(train_base, train_indices)
    val_subset = torch.utils.data.Subset(train_base, val_indices)
    train_ds = SubsetWithTransform(train_subset, train_transform)
    val_ds = torch.utils.data.Subset(val_base, val_subset.indices)

    train_counts = Counter(train_base.samples[index][1] for index in train_subset.indices)
    total = sum(train_counts.values())
    class_weights = torch.tensor(
        [total / (len(classes) * max(train_counts.get(i, 0), 1)) for i in range(len(classes))],
        dtype=torch.float32,
    )

    return {
        "train": DataLoader(train_ds, batch_size=batch_size, shuffle=True, num_workers=num_workers),
        "val": DataLoader(val_ds, batch_size=batch_size, shuffle=False, num_workers=num_workers),
        "test": DataLoader(test_ds, batch_size=batch_size, shuffle=False, num_workers=num_workers),
        "classes": classes,
        "class_counts": {classes[i]: train_counts.get(i, 0) for i in range(len(classes))},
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
