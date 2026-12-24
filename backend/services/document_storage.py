
import hashlib
import uuid
from pathlib import Path

from backend.core.config import settings


STORAGE_DIR = Path(settings.DOCUMENT_STORAGE_DIR).resolve()


def _document_path(filename: str) -> Path:
    file_path = (STORAGE_DIR / filename).resolve()

    if file_path.parent != STORAGE_DIR:
        raise ValueError("Invalid document storage path.")

    return file_path


def save_document(
    file_content: bytes,
    extension: str
) -> tuple[str, str]:

    STORAGE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    stored_filename = f"{uuid.uuid4().hex}{extension}"
    file_path = _document_path(stored_filename)

    file_hash = hashlib.sha256(file_content).hexdigest()

    try:
        with file_path.open("xb") as file:
            file.write(file_content)

    except Exception:
        if file_path.exists():
            file_path.unlink()

        raise

    return stored_filename, file_hash


def stage_document_deletion(stored_filename: str) -> str | None:
    """Atomically move a document out of its visible storage name."""
    source_path = _document_path(stored_filename)

    if not source_path.exists():
        return None

    staged_filename = f".{uuid.uuid4().hex}.deleting"
    staged_path = _document_path(staged_filename)
    source_path.replace(staged_path)

    return staged_filename


def restore_staged_document(
    staged_filename: str,
    stored_filename: str
) -> None:
    """Restore a staged document if its database deletion fails."""
    staged_path = _document_path(staged_filename)
    original_path = _document_path(stored_filename)

    if staged_path.exists():
        if original_path.exists():
            raise FileExistsError(
                "Cannot restore document because the original path exists."
            )

        staged_path.replace(original_path)


def finalize_staged_document_deletion(staged_filename: str) -> None:
    """Permanently remove a document after its database row is deleted."""
    staged_path = _document_path(staged_filename)

    if staged_path.exists():
        staged_path.unlink()


def delete_document(stored_filename: str) -> None:
    """Delete a stored document by its generated storage filename."""
    file_path = _document_path(stored_filename)

    if file_path.exists():
        file_path.unlink()
