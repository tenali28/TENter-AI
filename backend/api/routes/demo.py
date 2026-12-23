import re
from functools import lru_cache
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from ai_engine.embeddings.semantic_search import SemanticSearch
from ai_engine.rag.answer_question import (
    answer_question,
    DEFAULT_MODEL,
    DEFAULT_MIN_SIMILARITY,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]

DEMO_INDEX = (
    PROJECT_ROOT
    / "deployment_assets"
    / "embeddings"
    / "demo_embeddings.npz"
)

DEMO_CHUNKS = (
    PROJECT_ROOT
    / "deployment_assets"
    / "chunks"
    / "demo_chunks.jsonl"
)

router = APIRouter(
    prefix="/demo/rag",
    tags=["Public Demo"]
)


class DemoRAGRequest(BaseModel):
    question: str = Field(
        min_length=3,
        max_length=1000
    )

    source: Literal["document"] = "document"


@lru_cache(maxsize=1)
def get_demo_search_engine():

    if not DEMO_INDEX.is_file():
        raise FileNotFoundError(
            "Demo embedding index not found."
        )

    if not DEMO_CHUNKS.is_file():
        raise FileNotFoundError(
            "Demo knowledge chunks not found."
        )

    return SemanticSearch(
        DEMO_INDEX,
        DEMO_CHUNKS
    )


@router.post("/ask")
def ask_demo_question(payload: DemoRAGRequest):

    try:
        search_engine = get_demo_search_engine()

        answer, results, refusal_reason = answer_question(
            question=payload.question,
            search_engine=search_engine,
            model=DEFAULT_MODEL,
            top_k=3,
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
                "chunk_id": metadata.get("chunk_id"),
            })

        citations = sorted({
            int(number)
            for number in re.findall(
                r"\[(\d+)\]",
                answer or ""
            )
        })

        return {
            "message": "Demo RAG question processed successfully.",
            "source": "demo",
            "question": payload.question,
            "answer": answer or (
                "I couldn't find sufficiently relevant "
                "information in the demo knowledge base."
            ),
            "refusal": refusal_reason is not None,
            "refusal_reason": refusal_reason,
            "citations": citations,
            "retrieved_sources": retrieved_sources,
            "model": DEFAULT_MODEL,
        }

    except FileNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(error)
        )

    except RuntimeError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error)
        )