
import logging
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request


logger = logging.getLogger("tenter_ai.requests")


class RequestLoggingMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request: Request, call_next):

        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        start_time = time.perf_counter()

        try:
            response = await call_next(request)

            process_time = time.perf_counter() - start_time

            response.headers["X-Request-ID"] = request_id
            response.headers["X-Process-Time"] = f"{process_time:.6f}"

            logger.info(
                "Request completed | ID: %s | Method: %s | Path: %s | "
                "Status: %s | Duration: %.6f seconds",
                request_id,
                request.method,
                request.url.path,
                response.status_code,
                process_time
            )

            return response

        except Exception:
            process_time = time.perf_counter() - start_time

            logger.exception(
                "Request failed | ID: %s | Method: %s | Path: %s | "
                "Duration: %.6f seconds",
                request_id,
                request.method,
                request.url.path,
                process_time
            )

            raise
