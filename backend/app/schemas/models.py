# backend/app/schemas/models.py
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class ModelInfo(BaseModel):
    id: str
    name: str
    display_name: str
    description: str
    status: str
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    roc_auc: Optional[float] = None
    training_time_seconds: Optional[float] = None
    inference_time_ms: Optional[float] = None
    model_size_mb: Optional[float] = None
    num_parameters: Optional[int] = None
    dataset: str
    num_classes: int
    classes: list[str]
    created_at: str


class AnalysisRequest(BaseModel):
    model_name: str = Field(default="ResNet50", description="A model name returned by GET /api/models")
    save: bool = Field(default=False)


class AnalysisResult(BaseModel):
    id: str
    model_name: str
    image_id: str
    original_filename: str
    predicted_class: str
    predicted_label: str
    confidence: float
    probabilities: dict[str, float]
    gradcam_url: Optional[str] = None
    inference_time_ms: float
    dataset: str
    disclaimer: str
    created_at: str


class AnalysisHistory(BaseModel):
    items: list[AnalysisResult]
    total: int
    page: int
    limit: int


class TrainingEpoch(BaseModel):
    epoch: int
    train_loss: float
    train_accuracy: float
    val_loss: float
    val_accuracy: float


class ModelComparison(BaseModel):
    model_name: str
    display_name: str
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    roc_auc: Optional[float] = None
    training_time_seconds: Optional[float] = None
    inference_time_ms: Optional[float] = None
    model_size_mb: Optional[float] = None
    training_history: Optional[list[TrainingEpoch]] = None


class ReportRequest(BaseModel):
    analysis_id: str


class DashboardStats(BaseModel):
    total_images_analyzed: int
    total_analyses: int
    models_available: int
    recent_predictions: list[AnalysisResult]
    class_distribution: dict[str, int]
    model_usage: dict[str, int]


class HealthResponse(BaseModel):
    status: str
    version: str
    torch_version: str
    cuda_available: bool
    cuda_device: Optional[str]
    models_loaded: int
