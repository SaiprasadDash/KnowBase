
from pathlib import Path

from app.core.config import settings


def validate_storage_path(file_path: str) -> Path:
    storage_root = settings.DOCUMENT_STORAGE_PATH.resolve()
    requested_path = Path(file_path).resolve()

    # Ensure the requested file is inside the approved storage directory.
    if not requested_path.is_relative_to(storage_root):
        raise ValueError("File path is outside the approved storage directory")

    # Ensure the file exists.
    if not requested_path.is_file():
        raise FileNotFoundError("Document file not found")

    return requested_path
