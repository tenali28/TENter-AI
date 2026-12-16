
from fastapi import APIRouter

from backend.api.schemas.response import RootResponse
from backend.api.schemas.error import ErrorResponse
from backend.core.config import settings


router = APIRouter()


@router.get(
    "/",
    response_model=RootResponse,
    responses={500: {"model": ErrorResponse}}
)
async def root():
    return RootResponse(
        project=settings.APP_NAME,
        message="From Enterprise Data to Intelligent Decisions.",
        status="running"
    )
