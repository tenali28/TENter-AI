import logging
import re
from functools import lru_cache
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from ai_engine.embeddings.semantic_search import SemanticSearch
from ai_engine.rag.answer_question import (
    answer_question,
    DEFAULT_MODEL,
    DEFAULT_MIN_SIMILARITY,
)
from backend.authentication.dependencies import get_current_user
from backend.database.models.user import User


logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[3]

ASSETS_DIR = PROJECT_ROOT / "deployment_assets"

SOURCE_CONFIG = {
    "document": {
        "index": (
            ASSETS_DIR
            / "embeddings"
            / "document_embeddings.npz"
        ),
        "chunks": (
            ASSETS_DIR
            / "chunks"
            / "document_chunks.jsonl"
        ),
    },
    "incident": {
        "index": (
            ASSETS_DIR
            / "embeddings"
            / "incident_embeddings.npz"
        ),
        "chunks": (
            ASSETS_DIR
            / "chunks"
            / "incident_knowledge_chunks.jsonl"
        ),
    },
}


router = APIRouter(
    prefix="/rag",
    tags=["Retrieval-Augmented Generation"]
)


class RAGRequest(BaseModel):
    question: str = Field(
        min_length=3,
        max_length=2000
    )

    source: Literal["document", "incident"] = "document"

    top_k: int = Field(
        default=3,
        ge=1,
        le=10
    )


@lru_cache(maxsize=2)
def get_search_engine(source: str):

    if source not in SOURCE_CONFIG:
        raise ValueError(
            f"Unsupported RAG source: {source}"
        )

    config = SOURCE_CONFIG[source]

    if not config["index"].is_file():
        raise FileNotFoundError(
            f"Embedding index not found for source: {source}"
        )

    if not config["chunks"].is_file():
        raise FileNotFoundError(
            f"Chunk file not found for source: {source}"
        )

    return SemanticSearch(
        config["index"],
        config["chunks"]
    )


@router.post("/ask")
def ask_question(
    payload: RAGRequest,
    current_user: User = Depends(get_current_user)
):
    try:
        search_engine = get_search_engine(payload.source)

        answer, results, refusal_reason = answer_question(
            question=payload.question,
            search_engine=search_engine,
            model=DEFAULT_MODEL,
            top_k=payload.top_k,
            min_similarity=DEFAULT_MIN_SIMILARITY,
        )

        retrieved_sources = []

        for index, result in enumerate(results, start=1):

            metadata = result.get("metadata", {})

            retrieved_sources.append({
                "citation": f"[{index}]",
                "source_file": metadata.get(
                    "source_file",
                    "Unknown"
                ),
                "chunk_id": metadata.get(
                    "chunk_id"
                ),
            })

        citations = sorted({
            int(number)
            for number in re.findall(
                r"\[(\d+)\]",
                answer or ""
            )
        })

        return {
            "message": "RAG question processed successfully.",
            "source": payload.source,
            "question": payload.question,
            "answer": answer or "",
            "refusal": refusal_reason is not None,
            "refusal_reason": refusal_reason,
            "citations": citations,
            "retrieved_sources": retrieved_sources,
            "model": DEFAULT_MODEL,
        }

    except FileNotFoundError:
        logger.exception(
            "RAG knowledge-base files are missing for source '%s'.",
            payload.source
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The knowledge base is temporarily unavailable."
        )

    except RuntimeError:
        logger.exception(
            "RAG processing failed for source '%s'.",
            payload.source
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The RAG service is temporarily unavailable."
        )
