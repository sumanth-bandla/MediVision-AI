"""
ml/training/models.py

Defines all three model architectures:
  - ResNet50 (transfer learning, pretrained ImageNet)
  - VGG16    (transfer learning, pretrained ImageNet)
  - CustomCNN (designed from scratch)

Each factory function returns an nn.Module ready for fine-tuning.
"""
import torch
import torch.nn as nn
import torchvision.models as tvm
import logging

logger = logging.getLogger(__name__)


def build_resnet50(num_classes: int, pretrained: bool = True) -> nn.Module:
    """
    ResNet50 with pretrained ImageNet weights.
    Strategy: Freeze all layers, replace fc head, unfreeze last 2 blocks for fine-tuning.
    """
    weights = tvm.ResNet50_Weights.IMAGENET1K_V2 if pretrained else None
    model = tvm.resnet50(weights=weights)

    # Freeze backbone
    for param in model.parameters():
        param.requires_grad = False

    # Unfreeze layer3 and layer4 for fine-tuning
    for layer in [model.layer3, model.layer4]:
        for param in layer.parameters():
            param.requires_grad = True

    # Replace classification head
    in_features = model.fc.in_features
    model.fc = nn.Sequential(
        nn.Dropout(p=0.4),
        nn.Linear(in_features, 512),
        nn.ReLU(inplace=True),
        nn.Dropout(p=0.3),
        nn.Linear(512, num_classes),
    )

    total = sum(p.numel() for p in model.parameters())
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    logger.info(f"ResNet50: {total:,} total params, {trainable:,} trainable ({trainable/total*100:.1f}%)")
    return model


def build_vgg16(num_classes: int, pretrained: bool = True) -> nn.Module:
    """
    VGG16 with pretrained ImageNet weights.
    Strategy: Freeze feature extractor, replace classifier.
    """
    weights = tvm.VGG16_Weights.IMAGENET1K_V1 if pretrained else None
    model = tvm.vgg16(weights=weights)

    # Freeze all features
    for param in model.features.parameters():
        param.requires_grad = False

    # Unfreeze last 2 conv blocks (features[17:])
    for layer in list(model.features.children())[17:]:
        for param in layer.parameters():
            param.requires_grad = True

    # Replace classifier
    in_features = model.classifier[0].in_features
    model.classifier = nn.Sequential(
        nn.Linear(in_features, 2048),
        nn.ReLU(inplace=True),
        nn.Dropout(p=0.5),
        nn.Linear(2048, 512),
        nn.ReLU(inplace=True),
        nn.Dropout(p=0.4),
        nn.Linear(512, num_classes),
    )

    total = sum(p.numel() for p in model.parameters())
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    logger.info(f"VGG16: {total:,} total params, {trainable:,} trainable ({trainable/total*100:.1f}%)")
    return model


class _ConvBlock(nn.Module):
    def __init__(self, in_ch: int, out_ch: int, dropout: float = 0.0):
        super().__init__()
        layers: list[nn.Module] = [
            nn.Conv2d(in_ch, out_ch, 3, padding=1, bias=False),
            nn.BatchNorm2d(out_ch),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_ch, out_ch, 3, padding=1, bias=False),
            nn.BatchNorm2d(out_ch),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2, 2),
        ]
        if dropout > 0:
            layers.append(nn.Dropout2d(dropout))
        self.block = nn.Sequential(*layers)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.block(x)


class CustomCNN(nn.Module):
    """
    Custom CNN designed for 224×224 medical image classification.
    Architecture:
      Block1: 3→32   (conv×2 + BN + ReLU + pool + drop)
      Block2: 32→64  (conv×2 + BN + ReLU + pool + drop)
      Block3: 64→128 (conv×2 + BN + ReLU + pool + drop)
      Block4: 128→256 (conv×2 + BN + ReLU + AdaptivePool)
      Classifier: Flatten → 512 → 256 → num_classes
    """
    def __init__(self, num_classes: int):
        super().__init__()
        self.features = nn.Sequential(
            _ConvBlock(3, 32, dropout=0.25),
            _ConvBlock(32, 64, dropout=0.25),
            _ConvBlock(64, 128, dropout=0.25),
            nn.Conv2d(128, 256, 3, padding=1, bias=False),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),
            nn.Conv2d(256, 256, 3, padding=1, bias=False),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),
            nn.AdaptiveAvgPool2d((4, 4)),
        )
        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Linear(256 * 4 * 4, 512),
            nn.ReLU(inplace=True),
            nn.Dropout(0.5),
            nn.Linear(512, 256),
            nn.ReLU(inplace=True),
            nn.Dropout(0.4),
            nn.Linear(256, num_classes),
        )
        self._init_weights()

    def _init_weights(self):
        for m in self.modules():
            if isinstance(m, nn.Conv2d):
                nn.init.kaiming_normal_(m.weight, mode="fan_out", nonlinearity="relu")
            elif isinstance(m, nn.BatchNorm2d):
                nn.init.constant_(m.weight, 1)
                nn.init.constant_(m.bias, 0)
            elif isinstance(m, nn.Linear):
                nn.init.xavier_uniform_(m.weight)
                nn.init.constant_(m.bias, 0)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.classifier(self.features(x))


def build_custom_cnn(num_classes: int) -> nn.Module:
    model = CustomCNN(num_classes)
    total = sum(p.numel() for p in model.parameters())
    logger.info(f"CustomCNN: {total:,} total params (all trainable)")
    return model


class FocalLoss(nn.Module):
    """
    Focal Loss for class imbalance experiments.
    FL(p_t) = -alpha_t * (1 - p_t)^gamma * log(p_t)
    """
    def __init__(self, gamma: float = 2.0, alpha: torch.Tensor | None = None):
        super().__init__()
        self.gamma = gamma
        self.alpha = alpha

    def forward(self, inputs: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        ce = nn.functional.cross_entropy(inputs, targets, reduction="none", weight=self.alpha)
        p_t = torch.exp(-ce)
        return ((1 - p_t) ** self.gamma * ce).mean()
