
import hashlib
import uuid
from pathlib import Path

from backend.core.config import settings


STORAGE_DIR = Path(settings.DOCUMENT_STORAGE_DIR).resolve()


def save_document(
    file_content: bytes,
    extension: str
) -> tuple[str, str]:

    STORAGE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    stored_filename = f"{uuid.uuid4().hex}{extension}"
    file_path = STORAGE_DIR / stored_filename

    file_hash = hashlib.sha256(file_content).hexdigest()

    try:
        with file_path.open("xb") as file:
            file.write(file_content)

    except Exception:
        if file_path.exists():
            file_path.unlink()

        raise

    return stored_filename, file_hash


def delete_document(stored_filename: str) -> None:

    file_path = (STORAGE_DIR / stored_filename).resolve()

    if file_path.parent != STORAGE_DIR:
        raise ValueError("Invalid document storage path.")

    if file_path.exists():
        file_path.unlink()
