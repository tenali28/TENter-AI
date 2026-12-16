
from fastapi.testclient import TestClient

from backend.api.main import app
from backend.core.config import settings


client = TestClient(app)


def test_database_connection():
    response = client.get(
        f"{settings.API_PREFIX}/database/health"
    )

    assert response.status_code == 200

    assert response.json() == {
        "status": "connected",
        "database": "PostgreSQL",
        "message": "Database connection is healthy."
    }
