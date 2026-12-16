
from fastapi import APIRouter

from backend.api.schemas.response import HealthResponse
from backend.api.schemas.error import ErrorResponse
from backend.core.config import settings


router = APIRouter()


@router.get(
    "/health",
    response_model=HealthResponse,
    responses={500: {"model": ErrorResponse}}
)
async def health_check():
    return HealthResponse(
        status="healthy",
        application=settings.APP_NAME,
        version=settings.APP_VERSION
    )
