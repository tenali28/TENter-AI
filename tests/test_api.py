
from fastapi import FastAPI
from fastapi.testclient import TestClient
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.api.main import app
from backend.core.config import settings
from backend.core.exceptions import TENterAIException
from backend.core.error_handlers import (
    tenter_exception_handler,
    http_exception_handler,
    validation_exception_handler,
    unexpected_exception_handler
)


def create_test_app():
    test_app = FastAPI()

    test_app.add_exception_handler(
        TENterAIException,
        tenter_exception_handler
    )
    test_app.add_exception_handler(
        StarletteHTTPException,
        http_exception_handler
    )
    test_app.add_exception_handler(
        RequestValidationError,
        validation_exception_handler
    )
    test_app.add_exception_handler(
        Exception,
        unexpected_exception_handler
    )

    return test_app


client = TestClient(app)


def test_root_endpoint():
    response = client.get(f"{settings.API_PREFIX}/")

    assert response.status_code == 200
    assert response.json() == {
        "project": "TENter AI",
        "message": "From Enterprise Data to Intelligent Decisions.",
        "status": "running"
    }


def test_health_endpoint():
    response = client.get(f"{settings.API_PREFIX}/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "application": "TENter AI",
        "version": "0.1.0"
    }


def test_custom_exception_handler():
    test_app = create_test_app()

    @test_app.get("/test-error")
    async def test_error():
        raise TENterAIException(
            status_code=400,
            error="TEST_ERROR",
            message="This is a test error."
        )

    response = TestClient(test_app).get("/test-error")

    assert response.status_code == 400
    assert response.json()["error"] == "TEST_ERROR"


def test_http_exception_handler():
    test_app = create_test_app()

    @test_app.get("/test-http-error")
    async def test_http_error():
        raise StarletteHTTPException(
            status_code=404,
            detail="Resource not found."
        )

    response = TestClient(test_app).get("/test-http-error")

    assert response.status_code == 404
    assert response.json()["error"] == "HTTP_ERROR"


def test_validation_exception_handler():
    test_app = create_test_app()

    @test_app.get("/test-validation")
    async def test_validation(value: int):
        return {"value": value}

    response = TestClient(test_app).get(
        "/test-validation",
        params={"value": "invalid"}
    )

    assert response.status_code == 422
    assert response.json()["error"] == "VALIDATION_ERROR"


def test_unexpected_exception_handler():
    test_app = create_test_app()

    @test_app.get("/test-server-error")
    async def test_server_error():
        raise RuntimeError("Internal test failure")

    response = TestClient(
        test_app,
        raise_server_exceptions=False
    ).get("/test-server-error")

    assert response.status_code == 500
    assert response.json()["error"] == "INTERNAL_SERVER_ERROR"


def test_request_logging_headers():
    response = client.get(f"{settings.API_PREFIX}/health")

    assert response.status_code == 200
    assert "X-Request-ID" in response.headers
    assert "X-Process-Time" in response.headers

    assert len(response.headers["X-Request-ID"]) == 36
    assert float(response.headers["X-Process-Time"]) >= 0


def test_request_ids_are_unique():
    first_response = client.get(f"{settings.API_PREFIX}/health")
    second_response = client.get(f"{settings.API_PREFIX}/health")

    first_id = first_response.headers["X-Request-ID"]
    second_id = second_response.headers["X-Request-ID"]

    assert first_id != second_id
def test_database_health_endpoint():
    response = client.get(
        f"{settings.API_PREFIX}/database/health"
    )

    assert response.status_code == 200
    assert response.json() == {
        "status": "connected",
        "database": "PostgreSQL",
        "message": "Database connection is healthy."
    }