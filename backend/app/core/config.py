# backend/app/core/config.py
from pydantic_settings import BaseSettings
from pydantic import field_validator
from pathlib import Path
import tempfile

BACKEND_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
BACKEND_DIR = Path(__file__).resolve().parents[2]

class Settings(BaseSettings):
    # App
    APP_NAME: str = "MediVision AI"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    API_PREFIX: str = "/api"

    # Supabase
    SUPABASE_URL: str = ""
    SUPABASE_PUBLISHABLE_KEY: str = ""
    SUPABASE_SECRET_KEY: str = ""
    SUPABASE_JWKS_URL: str = ""

    # Optional third-party visual observations (not classifier predictions)
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    GEMINI_TIMEOUT_SECONDS: int = 60

    # ML
    CHECKPOINT_DIR: Path = BACKEND_DIR / "checkpoints"
    TEMP_UPLOAD_DIR: Path = Path(tempfile.gettempdir()) / "medivision_uploads"
    GRADCAM_OUTPUT_DIR: Path = Path(tempfile.gettempdir()) / "medivision_gradcam"

    # Dataset paths
    BRAIN_TUMOR_DATASET: Path = Path(__file__).parent.parent.parent.parent.parent / "archive"
    SKIN_DATASET: Path = Path(__file__).parent.parent.parent.parent.parent / "skin"

    # Security
    MAX_UPLOAD_SIZE_MB: int = 20
    RATE_LIMIT_PER_MINUTE: int = 30
    ALLOWED_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ]

    # Inference
    DEVICE: str = "auto"  # auto | cpu | cuda

    class Config:
        env_file = BACKEND_ENV_FILE
        env_file_encoding = "utf-8"

    @field_validator("DEBUG", mode="before")
    @classmethod
    def normalize_debug_value(cls, value):
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"release", "production", "prod"}:
                return False
            if normalized in {"development", "dev"}:
                return True
        return value

settings = Settings()

# Ensure temp dirs exist
settings.TEMP_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
settings.GRADCAM_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
