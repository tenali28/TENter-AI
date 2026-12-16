
from fastapi import Request
from fastapi.responses import JSONResponse

from backend.api.schemas.error import ErrorResponse
from backend.core.exceptions import TENterAIException


async def tenter_exception_handler(
    request: Request,
    exc: TENterAIException
):
    response = ErrorResponse(
        error=exc.error,
        message=exc.message,
        status_code=exc.status_code
    )

    return JSONResponse(
        status_code=exc.status_code,
        content=response.model_dump()
    )
