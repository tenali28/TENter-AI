
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.api.schemas.error import ErrorResponse
from backend.core.exceptions import TENterAIException


def create_error_response(
    status_code: int,
    error: str,
    message: str
):
    response = ErrorResponse(
        error=error,
        message=message,
        status_code=status_code
    )

    return JSONResponse(
        status_code=status_code,
        content=response.model_dump()
    )


async def tenter_exception_handler(
    request: Request,
    exc: TENterAIException
):
    return create_error_response(
        status_code=exc.status_code,
        error=exc.error,
        message=exc.message
    )


async def http_exception_handler(
    request: Request,
    exc: StarletteHTTPException
):
    message = (
        exc.detail
        if isinstance(exc.detail, str)
        else "An HTTP error occurred."
    )

    return create_error_response(
        status_code=exc.status_code,
        error="HTTP_ERROR",
        message=message
    )


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError
):
    return create_error_response(
        status_code=422,
        error="VALIDATION_ERROR",
        message="The request contains invalid data."
    )


async def unexpected_exception_handler(
    request: Request,
    exc: Exception
):
    return create_error_response(
        status_code=500,
        error="INTERNAL_SERVER_ERROR",
        message="An unexpected server error occurred."
    )
