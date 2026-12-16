
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.core.config import settings
from backend.core.exceptions import TENterAIException
from backend.core.error_handlers import (
    tenter_exception_handler,
    http_exception_handler,
    validation_exception_handler,
    unexpected_exception_handler
)

from backend.api.routes import root, health


app = FastAPI(
    title=settings.APP_NAME,
    description=settings.APP_DESCRIPTION,
    version=settings.APP_VERSION,
    debug=settings.DEBUG
)


app.add_exception_handler(
    TENterAIException,
    tenter_exception_handler
)

app.add_exception_handler(
    StarletteHTTPException,
    http_exception_handler
)

app.add_exception_handler(
    RequestValidationError,
    validation_exception_handler
)

app.add_exception_handler(
    Exception,
    unexpected_exception_handler
)


app.include_router(
    root.router,
    prefix=settings.API_PREFIX
)

app.include_router(
    health.router,
    prefix=settings.API_PREFIX
)
