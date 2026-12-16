
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.api.main import app
from backend.core.exceptions import TENterAIException
from backend.core.error_handlers import (
    tenter_exception_handler,
    http_exception_handler,
    validation_exception_handler,
    unexpected_exception_handler
)
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException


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
error_client = TestClient(
    create_test_app(),
    raise_server_exceptions=False
)


def test_root_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "project": "TENter AI",
        "message": "From Enterprise Data to Intelligent Decisions.",
        "status": "running"
    }


def test_health_endpoint():
    response = client.get("/health")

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
    assert response.json()["message"] == "Resource not found."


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
