"""
backend/app/utils/image_utils.py
Shared image validation and processing utilities.
"""
from PIL import Image
from pathlib import Path
import io


ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif"}
MIN_DIM = 32   # pixels
MAX_DIM = 8192 # pixels


def validate_image_file(path: Path) -> tuple[bool, str]:
    """
    Open and verify an image file.
    Returns (is_valid, error_message).
    """
    if path.suffix.lower() not in ALLOWED_EXTENSIONS:
        return False, f"Unsupported format: {path.suffix}. Use {', '.join(ALLOWED_EXTENSIONS)}."
    try:
        with Image.open(path) as img:
            img.verify()
        # Re-open for size check (verify closes the file)
        with Image.open(path) as img:
            w, h = img.size
            if w < MIN_DIM or h < MIN_DIM:
                return False, f"Image too small ({w}x{h}). Minimum {MIN_DIM}x{MIN_DIM}."
            if w > MAX_DIM or h > MAX_DIM:
                return False, f"Image too large ({w}x{h}). Maximum {MAX_DIM}x{MAX_DIM}."
        return True, ""
    except Exception as e:
        return False, f"Invalid image file: {e}"


def image_to_bytes(image: Image.Image, format: str = "JPEG", quality: int = 90) -> bytes:
    buf = io.BytesIO()
    image.save(buf, format=format, quality=quality)
    return buf.getvalue()


def resize_image(image: Image.Image, size: int = 224) -> Image.Image:
    return image.resize((size, size), Image.LANCZOS)
