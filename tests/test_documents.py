
import io
import uuid

import pymupdf
import pytest
from fastapi.testclient import TestClient

from conftest import TestSessionLocal
from backend.api.main import app
from backend.core.config import settings
from backend.database.models.document import Document
from backend.database.models.user import User
from backend.services.documents import remove_user_document
from backend.services.document_storage import STORAGE_DIR


client = TestClient(app)
API_PREFIX = settings.API_PREFIX


def create_test_user():
    email = f"document-{uuid.uuid4().hex}@example.com"
    password = "StrongPassword123!"

    registration = client.post(
        f"{API_PREFIX}/auth/register",
        json={
            "email": email,
            "full_name": "Document Test",
            "password": password
        }
    )

    assert registration.status_code == 201

    login = client.post(
        f"{API_PREFIX}/auth/login",
        json={
            "email": email,
            "password": password
        }
    )

    assert login.status_code == 200

    return login.json()["access_token"]


def create_pdf():
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text(
        (72, 72),
        "TENter AI Document Intelligence Test"
    )

    content = document.tobytes()
    document.close()

    return content


def test_upload_text_document():
    token = create_test_user()

    response = client.post(
        f"{API_PREFIX}/documents/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={
            "file": (
                "test.txt",
                b"Hello TENter AI document processing.",
                "text/plain"
            )
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["original_filename"] == "test.txt"
    assert data["file_type"] == "txt"
    assert data["file_size"] > 0
    assert data["processing_status"] == "completed"
    assert "stored_filename" not in data


def test_upload_pdf_document():
    token = create_test_user()

    response = client.post(
        f"{API_PREFIX}/documents/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={
            "file": (
                "test.pdf",
                create_pdf(),
                "application/pdf"
            )
        }
    )

    assert response.status_code == 201
    assert response.json()["file_type"] == "pdf"


def test_retrieve_document_with_extracted_text():
    token = create_test_user()

    upload = client.post(
        f"{API_PREFIX}/documents/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={
            "file": (
                "content.txt",
                b"TENter AI extracts document text.",
                "text/plain"
            )
        }
    )

    document_id = upload.json()["id"]

    response = client.get(
        f"{API_PREFIX}/documents/{document_id}",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert "TENter AI extracts document text." in response.json()["extracted_text"]


def test_list_user_documents():
    token = create_test_user()

    client.post(
        f"{API_PREFIX}/documents/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={
            "file": (
                "list.txt",
                b"Document listing test.",
                "text/plain"
            )
        }
    )

    response = client.get(
        f"{API_PREFIX}/documents",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert len(response.json()) >= 1


def test_upload_rejects_unsupported_file():
    token = create_test_user()

    response = client.post(
        f"{API_PREFIX}/documents/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={
            "file": (
                "test.exe",
                b"Executable content",
                "application/octet-stream"
            )
        }
    )

    assert response.status_code == 400
    assert response.json()["error"] == "INVALID_DOCUMENT"


def test_upload_rejects_invalid_pdf():
    token = create_test_user()

    response = client.post(
        f"{API_PREFIX}/documents/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={
            "file": (
                "invalid.pdf",
                b"This is not a PDF.",
                "application/pdf"
            )
        }
    )

    assert response.status_code == 400
    assert response.json()["error"] == "INVALID_DOCUMENT"


def test_upload_rejects_empty_document():
    token = create_test_user()

    response = client.post(
        f"{API_PREFIX}/documents/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={
            "file": (
                "empty.txt",
                b"",
                "text/plain"
            )
        }
    )

    assert response.status_code == 400
    assert response.json()["error"] == "INVALID_DOCUMENT"


def test_upload_rejects_oversized_document():
    token = create_test_user()

    oversized_content = b"A" * (
        settings.MAX_DOCUMENT_SIZE_MB * 1024 * 1024 + 1
    )

    response = client.post(
        f"{API_PREFIX}/documents/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={
            "file": (
                "large.txt",
                oversized_content,
                "text/plain"
            )
        }
    )

    assert response.status_code == 413
    assert response.json()["error"] == "DOCUMENT_TOO_LARGE"



def test_upload_uses_configured_size_limit(monkeypatch):
    token = create_test_user()
    configured_limit_mb = 11
    monkeypatch.setattr(
        settings,
        "MAX_DOCUMENT_SIZE_MB",
        configured_limit_mb
    )
    content = b"A" * (10 * 1024 * 1024 + 2)

    response = client.post(
        f"{API_PREFIX}/documents/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={
            "file": (
                "within-configured-limit.txt",
                content,
                "text/plain"
            )
        }
    )

    assert response.status_code == 201
    assert response.json()["file_size"] == len(content)


def test_user_cannot_access_another_users_document():
    first_token = create_test_user()
    second_token = create_test_user()

    upload = client.post(
        f"{API_PREFIX}/documents/upload",
        headers={"Authorization": f"Bearer {first_token}"},
        files={
            "file": (
                "private.txt",
                b"Private document.",
                "text/plain"
            )
        }
    )

    document_id = upload.json()["id"]

    response = client.get(
        f"{API_PREFIX}/documents/{document_id}",
        headers={"Authorization": f"Bearer {second_token}"}
    )

    assert response.status_code == 404


def test_delete_document():
    token = create_test_user()

    upload = client.post(
        f"{API_PREFIX}/documents/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={
            "file": (
                "delete.txt",
                b"Document to delete.",
                "text/plain"
            )
        }
    )

    document_id = upload.json()["id"]

    db = TestSessionLocal()
    document = db.get(Document, uuid.UUID(document_id))
    stored_path = STORAGE_DIR / document.stored_filename
    assert stored_path.exists()
    db.close()

    response = client.delete(
        f"{API_PREFIX}/documents/{document_id}",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["document_id"] == document_id
    assert not stored_path.exists()

    retrieval = client.get(
        f"{API_PREFIX}/documents/{document_id}",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert retrieval.status_code == 404


def test_delete_restores_file_when_database_commit_fails(monkeypatch):
    token = create_test_user()

    upload = client.post(
        f"{API_PREFIX}/documents/upload",
        headers={"Authorization": f"Bearer {token}"},
        files={
            "file": (
                "restore.txt",
                b"Document must be restored after failed deletion.",
                "text/plain"
            )
        }
    )

    document_id = uuid.UUID(upload.json()["id"])

    db = TestSessionLocal()
    document = db.get(Document, document_id)
    user = db.get(User, document.owner_id)
    stored_path = STORAGE_DIR / document.stored_filename
    assert stored_path.exists()

    def fail_commit():
        raise RuntimeError("Simulated database commit failure.")

    monkeypatch.setattr(db, "commit", fail_commit)

    with pytest.raises(RuntimeError, match="Simulated database commit failure"):
        remove_user_document(db, user, document_id)

    assert stored_path.exists()
    assert db.get(Document, document_id) is not None
    assert not list(STORAGE_DIR.glob("*.deleting"))
    db.close()


def test_document_endpoints_require_authentication():
    response = client.get(
        f"{API_PREFIX}/documents"
    )

    assert response.status_code == 401
