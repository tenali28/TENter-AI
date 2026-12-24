
import logging
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.config import settings
from backend.core.exceptions import TENterAIException
from backend.database.models.document import Document
from backend.database.models.user import User
from backend.services.document_processing import (
    extract_document_text,
    validate_document
)
from backend.services.document_storage import (
    save_document,
    delete_document,
    stage_document_deletion,
    restore_staged_document,
    finalize_staged_document_deletion
)


logger = logging.getLogger(__name__)


def upload_document(
    db: Session,
    user: User,
    filename: str,
    file_content: bytes
) -> Document:

    if len(file_content) > settings.MAX_DOCUMENT_SIZE_MB * 1024 * 1024:
        raise TENterAIException(
            status_code=413,
            error="DOCUMENT_TOO_LARGE",
            message="The document exceeds the maximum allowed size."
        )

    try:
        extension = validate_document(filename, file_content)
        extracted_text = extract_document_text(file_content, extension)

    except ValueError as exc:
        raise TENterAIException(
            status_code=400,
            error="INVALID_DOCUMENT",
            message=str(exc)
        )

    safe_filename = filename.replace("\\", "/").split("/")[-1].strip()

    if not safe_filename or len(safe_filename) > 255:
        raise TENterAIException(
            status_code=400,
            error="INVALID_FILENAME",
            message="The document filename is invalid."
        )

    stored_filename, file_hash = save_document(
        file_content,
        extension
    )

    document = Document(
        owner_id=user.id,
        original_filename=safe_filename,
        stored_filename=stored_filename,
        file_type=extension.lstrip("."),
        file_size=len(file_content),
        file_hash=file_hash,
        extracted_text=extracted_text,
        processing_status="completed"
    )

    try:
        db.add(document)
        db.commit()
        db.refresh(document)

    except Exception:
        db.rollback()
        delete_document(stored_filename)
        raise

    return document


def list_user_documents(
    db: Session,
    user: User,
    limit: int = 20,
    offset: int = 0
) -> list[Document]:

    return db.scalars(
        select(Document)
        .where(Document.owner_id == user.id)
        .order_by(Document.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()


def get_user_document(
    db: Session,
    user: User,
    document_id: uuid.UUID
) -> Document:

    document = db.scalar(
        select(Document).where(
            Document.id == document_id,
            Document.owner_id == user.id
        )
    )

    if document is None:
        raise TENterAIException(
            status_code=404,
            error="DOCUMENT_NOT_FOUND",
            message="The requested document was not found."
        )

    return document


def remove_user_document(
    db: Session,
    user: User,
    document_id: uuid.UUID
) -> None:

    document = get_user_document(
        db,
        user,
        document_id
    )

    stored_filename = document.stored_filename
    staged_filename = stage_document_deletion(stored_filename)

    try:
        db.delete(document)
        db.commit()

    except Exception:
        db.rollback()

        if staged_filename is not None:
            try:
                restore_staged_document(
                    staged_filename,
                    stored_filename
                )
            except OSError:
                logger.exception(
                    "Failed to restore staged document %s after database "
                    "deletion failed.",
                    staged_filename
                )

        raise

    if staged_filename is not None:
        try:
            finalize_staged_document_deletion(staged_filename)
        except OSError:
            # The database row is already deleted. Keep the staged filename
            # hidden and log it for operational cleanup rather than returning
            # an error that would imply the deletion was rolled back.
            logger.exception(
                "Document row was deleted, but staged file cleanup failed: %s",
                staged_filename
            )
