
import uuid

from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from sqlalchemy.orm import Session

from backend.api.schemas.document import (
    DocumentResponse,
    DocumentDetailResponse,
    DocumentDeleteResponse
)
from backend.authentication.dependencies import get_current_user
from backend.database.models.user import User
from backend.database.session import get_db
from backend.core.config import settings
from backend.services.documents import (
    upload_document,
    list_user_documents,
    get_user_document,
    remove_user_document
)


router = APIRouter(
    prefix="/documents",
    tags=["Document Intelligence"]
)


@router.post(
    "/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED
)
async def upload(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    filename = file.filename or ""

    max_upload_size = settings.MAX_DOCUMENT_SIZE_MB * 1024 * 1024
    file_content = await file.read(max_upload_size + 1)

    return upload_document(
        db=db,
        user=current_user,
        filename=filename,
        file_content=file_content
    )


@router.get(
    "",
    response_model=list[DocumentResponse]
)
def list_documents(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return list_user_documents(
        db=db,
        user=current_user,
        limit=limit,
        offset=offset
    )


@router.get(
    "/{document_id}",
    response_model=DocumentDetailResponse
)
def get_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return get_user_document(
        db=db,
        user=current_user,
        document_id=document_id
    )


@router.delete(
    "/{document_id}",
    response_model=DocumentDeleteResponse
)
def delete_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    remove_user_document(
        db=db,
        user=current_user,
        document_id=document_id
    )

    return DocumentDeleteResponse(
        message="Document deleted successfully.",
        document_id=document_id
    )
