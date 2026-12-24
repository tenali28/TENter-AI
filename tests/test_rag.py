import pytest

from fastapi.testclient import TestClient

from backend.api.main import app
from backend.api.routes import rag


@pytest.fixture
def rag_client():
    previous_override = app.dependency_overrides.get(
        rag.get_current_user
    )

    app.dependency_overrides[rag.get_current_user] = (
        lambda: object()
    )

    rag.get_search_engine.cache_clear()

    with TestClient(app) as client:
        yield client

    rag.get_search_engine.cache_clear()

    if previous_override is None:
        app.dependency_overrides.pop(
            rag.get_current_user,
            None
        )
    else:
        app.dependency_overrides[
            rag.get_current_user
        ] = previous_override


@pytest.mark.parametrize(
    ("source", "expected_file", "expected_chunk"),
    [
        (
            "document",
            "sample.docx",
            "sample.docx::0001"
        ),
        (
            "incident",
            "incident_category_distribution.md",
            "incident_category_distribution.md::0001"
        ),
    ]
)
def test_rag_source_isolation(
    rag_client,
    monkeypatch,
    source,
    expected_file,
    expected_chunk
):
    created_engines = []
    answer_calls = []

    class FakeSemanticSearch:

        def __init__(self, index_path, chunks_path):
            self.index_path = index_path
            self.chunks_path = chunks_path

            created_engines.append(self)

    def fake_answer_question(**kwargs):
        answer_calls.append(kwargs)

        return (
            "Test answer. [1]",
            [
                {
                    "metadata": {
                        "source_file": expected_file,
                        "chunk_id": expected_chunk
                    }
                }
            ],
            None
        )

    monkeypatch.setattr(
        rag,
        "SemanticSearch",
        FakeSemanticSearch
    )

    monkeypatch.setattr(
        rag,
        "answer_question",
        fake_answer_question
    )

    response = rag_client.post(
        "/api/v1/rag/ask",
        json={
            "question": "Test RAG source isolation",
            "source": source,
            "top_k": 3
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["source"] == source
    assert data["refusal"] is False
    assert data["answer"] == "Test answer. [1]"
    assert data["citations"] == [1]

    assert len(created_engines) == 1
    assert len(answer_calls) == 1

    engine = created_engines[0]

    assert engine.index_path == (
        rag.SOURCE_CONFIG[source]["index"]
    )

    assert engine.chunks_path == (
        rag.SOURCE_CONFIG[source]["chunks"]
    )

    assert answer_calls[0]["search_engine"] is engine
    assert answer_calls[0]["top_k"] == 3

    retrieved_sources = data["retrieved_sources"]

    assert len(retrieved_sources) == 1

    assert retrieved_sources[0]["source_file"] == (
        expected_file
    )

    assert retrieved_sources[0]["chunk_id"] == (
        expected_chunk
    )


def test_document_and_incident_paths_are_separate():

    document_config = rag.SOURCE_CONFIG["document"]
    incident_config = rag.SOURCE_CONFIG["incident"]

    assert document_config["index"] != incident_config["index"]
    assert document_config["chunks"] != incident_config["chunks"]

    assert (
        document_config["chunks"].name
        == "document_chunks.jsonl"
    )

    assert (
        incident_config["chunks"].name
        == "incident_knowledge_chunks.jsonl"
    )


def test_rag_rejects_invalid_source(rag_client):

    response = rag_client.post(
        "/api/v1/rag/ask",
        json={
            "question": "Test RAG source validation",
            "source": "unknown",
            "top_k": 3
        }
    )

    assert response.status_code == 422
    assert response.json()["error"] == "VALIDATION_ERROR"


def test_rag_requires_authentication():

    client = TestClient(app)

    response = client.post(
        "/api/v1/rag/ask",
        json={
            "question": "Test authentication",
            "source": "document",
            "top_k": 3
        }
    )

    assert response.status_code == 401


def test_rag_missing_knowledge_base_returns_safe_error(
    rag_client,
    monkeypatch,
    caplog
):
    internal_path = "/srv/tenter-ai/private/document_embeddings.npz"

    def raise_missing_file(source):
        raise FileNotFoundError(
            f"Embedding index not found: {internal_path}"
        )

    monkeypatch.setattr(
        rag,
        "get_search_engine",
        raise_missing_file
    )

    with caplog.at_level("ERROR", logger=rag.__name__):
        response = rag_client.post(
            "/api/v1/rag/ask",
            json={
                "question": "Test missing knowledge base",
                "source": "document",
                "top_k": 3
            }
        )

    assert response.status_code == 500
    assert response.json()["message"] == (
        "The knowledge base is temporarily unavailable."
    )
    assert internal_path not in response.text
    assert internal_path in caplog.text


def test_rag_runtime_failure_returns_safe_error(
    rag_client,
    monkeypatch,
    caplog
):
    internal_detail = "Provider token rejected for account private-account-123"

    def raise_runtime_error(source):
        raise RuntimeError(internal_detail)

    monkeypatch.setattr(
        rag,
        "get_search_engine",
        raise_runtime_error
    )

    with caplog.at_level("ERROR", logger=rag.__name__):
        response = rag_client.post(
            "/api/v1/rag/ask",
            json={
                "question": "Test RAG runtime failure",
                "source": "incident",
                "top_k": 3
            }
        )

    assert response.status_code == 503
    assert response.json()["message"] == (
        "The RAG service is temporarily unavailable."
    )
    assert internal_detail not in response.text
    assert internal_detail in caplog.text
