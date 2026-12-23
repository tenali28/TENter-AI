
import argparse
import json
import os
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
import onnxruntime as ort
from huggingface_hub import snapshot_download
from tokenizers import Tokenizer


PROJECT_ROOT = Path(__file__).resolve().parents[2]

ASSETS_DIR = PROJECT_ROOT / "deployment_assets"

DEFAULT_INDEX = (
    ASSETS_DIR / "embeddings" / "document_embeddings.npz"
)

DEFAULT_CHUNKS = (
    ASSETS_DIR / "chunks" / "document_chunks.jsonl"
)

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
MODEL_DIMENSIONS = 384
MAX_SEQUENCE_LENGTH = 256


@lru_cache(maxsize=1)
def load_embedding_model(model_name):
    """Load and reuse a lightweight ONNX embedding model."""

    model_directory = Path(
        snapshot_download(
            repo_id=model_name,
            allow_patterns=[
                "tokenizer.json",
                "onnx/model.onnx",
            ],
        )
    )

    tokenizer_path = model_directory / "tokenizer.json"
    onnx_path = model_directory / "onnx" / "model.onnx"

    if not tokenizer_path.exists():
        raise FileNotFoundError(
            f"Tokenizer file not found: {tokenizer_path}"
        )

    if not onnx_path.exists():
        raise FileNotFoundError(
            f"ONNX model file not found: {onnx_path}"
        )

    tokenizer = Tokenizer.from_file(str(tokenizer_path))

    tokenizer.enable_truncation(
        max_length=MAX_SEQUENCE_LENGTH
    )

    tokenizer.enable_padding(
        pad_id=0,
        pad_token="[PAD]",
    )

    session_options = ort.SessionOptions()
    session_options.intra_op_num_threads = 1
    session_options.inter_op_num_threads = 1
    session_options.graph_optimization_level = (
        ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    )

    session = ort.InferenceSession(
        str(onnx_path),
        sess_options=session_options,
        providers=["CPUExecutionProvider"],
    )

    return tokenizer, session


def generate_embeddings(texts, model_name):
    """Generate normalized sentence embeddings using standalone ONNX."""

    if not texts:
        raise ValueError("At least one text is required.")

    tokenizer, session = load_embedding_model(model_name)

    encoded = tokenizer.encode_batch(texts)

    input_ids = np.asarray(
        [item.ids for item in encoded],
        dtype=np.int64,
    )

    attention_mask = np.asarray(
        [item.attention_mask for item in encoded],
        dtype=np.int64,
    )

    token_type_ids = np.asarray(
        [item.type_ids for item in encoded],
        dtype=np.int64,
    )

    available_inputs = {
        item.name for item in session.get_inputs()
    }

    model_inputs = {}

    if "input_ids" in available_inputs:
        model_inputs["input_ids"] = input_ids

    if "attention_mask" in available_inputs:
        model_inputs["attention_mask"] = attention_mask

    if "token_type_ids" in available_inputs:
        model_inputs["token_type_ids"] = token_type_ids

    if not model_inputs:
        raise RuntimeError(
            "The ONNX model has no recognized input tensors."
        )

    outputs = session.run(
        None,
        model_inputs,
    )

    token_embeddings = outputs[0].astype(np.float32)

    expanded_mask = attention_mask[:, :, None].astype(
        np.float32
    )

    summed_embeddings = (
        token_embeddings * expanded_mask
    ).sum(axis=1)

    summed_mask = np.maximum(
        expanded_mask.sum(axis=1),
        1e-9,
    )

    sentence_embeddings = (
        summed_embeddings / summed_mask
    )

    norms = np.maximum(
        np.linalg.norm(
            sentence_embeddings,
            axis=1,
            keepdims=True,
        ),
        1e-12,
    )

    sentence_embeddings = (
        sentence_embeddings / norms
    )

    return sentence_embeddings.astype(np.float32)


CATEGORY_TERMS = {
    "category",
    "categories",
}

DISTRIBUTION_TERMS = {
    "distribution",
    "distributions",
    "frequency",
    "frequencies",
    "frequent",
    "frequently",
    "count",
    "counts",
    "percentage",
    "percentages",
    "top",
    "highest",
    "most",
    "ranked",
}

DOMAIN_TERMS = {
    "contact": {"contact", "phone", "email", "service"},
    "impact": {"impact", "high", "medium", "low"},
    "urgency": {"urgency", "high", "medium", "low"},
}


def tokenize(text):
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def is_markdown_table(text):

    lines = text.splitlines()

    for index in range(len(lines) - 1):

        header = lines[index].strip()
        separator = lines[index + 1].strip()

        if (
            "|" in header
            and "|" in separator
            and re.fullmatch(r"[\|\-:\s]+", separator)
        ):
            return True

    return False


def calculate_ranking_score(query, result):

    similarity = result["similarity"]
    text = result["text"]
    metadata = result["metadata"]

    score = similarity

    query_tokens = tokenize(query)
    text_tokens = tokenize(text)

    source_file = metadata.get(
        "source_file", ""
    ).lower()

    table_detected = is_markdown_table(text)

    if not table_detected:
        return score

    query_requests_distribution = bool(
        query_tokens & DISTRIBUTION_TERMS
    )

    query_requests_categories = bool(
        query_tokens & CATEGORY_TERMS
    )

    if query_requests_distribution:
        score += 0.12

    if query_requests_categories and "category" in source_file:
        score += 0.20

    for domain, domain_tokens in DOMAIN_TERMS.items():

        if domain in query_tokens:

            if domain in text_tokens:
                score += 0.15

    return score


class SemanticSearch:

    def __init__(self, index_path, chunks_path):

        index_path = Path(index_path)
        chunks_path = Path(chunks_path)

        if not index_path.exists():
            raise FileNotFoundError(
                f"Embedding index not found: {index_path}"
            )

        if not chunks_path.exists():
            raise FileNotFoundError(
                f"Document chunks not found: {chunks_path}"
            )

        with np.load(index_path, allow_pickle=False) as data:

            self.embeddings = data["embeddings"].astype(
                np.float32
            )

            self.metadata = json.loads(
                str(data["metadata"].item())
            )

            self.model_name = str(
                data["model_name"].item()
            )

        if self.model_name != MODEL_NAME:
            raise ValueError(
                f"Index model mismatch: {self.model_name}"
            )

        if self.embeddings.ndim != 2:
            raise ValueError(
                "Embedding index must be two-dimensional."
            )

        if self.embeddings.shape[1] != MODEL_DIMENSIONS:
            raise ValueError(
                f"Expected {MODEL_DIMENSIONS} embedding dimensions, "
                f"received {self.embeddings.shape[1]}."
            )

        if len(self.metadata) != len(self.embeddings):
            raise ValueError(
                "Embedding and metadata counts do not match."
            )

        if not np.isfinite(self.embeddings).all():
            raise ValueError(
                "Embedding index contains invalid values."
            )

        self.chunk_texts = {}

        with chunks_path.open(
            "r",
            encoding="utf-8",
        ) as file:

            for line_number, line in enumerate(
                file,
                start=1,
            ):

                if not line.strip():
                    continue

                chunk = json.loads(line)

                chunk_id = chunk.get("chunk_id")
                chunk_text = chunk.get("text", "").strip()

                if chunk_id and chunk_text:
                    self.chunk_texts[chunk_id] = chunk_text

        missing_chunks = [
            item["chunk_id"]
            for item in self.metadata
            if item.get("chunk_id") not in self.chunk_texts
        ]

        if missing_chunks:
            raise ValueError(
                f"{len(missing_chunks)} indexed chunks "
                "are missing their source text."
            )

        self.model_name = MODEL_NAME

        print(
            f"Index loaded: {len(self.embeddings)} chunks"
        )

        print(
            f"Embedding dimensions: {self.embeddings.shape[1]}"
        )

        print(
            f"Chunk texts loaded: {len(self.chunk_texts)}"
        )

    def search(self, query, top_k=3):

        if not query.strip():
            raise ValueError(
                "Search query cannot be empty."
            )

        if top_k < 1:
            raise ValueError(
                "top_k must be at least 1."
            )

        query_embedding = generate_embeddings(
            [query],
            self.model_name,
        )

        if query_embedding.shape[1] != self.embeddings.shape[1]:
            raise ValueError(
                "Query and document embedding dimensions do not match."
            )

        similarities = np.dot(
            self.embeddings,
            query_embedding[0],
        )

        results = []

        for index, similarity in enumerate(similarities):

            metadata = self.metadata[index]
            chunk_id = metadata["chunk_id"]

            result = {
                "metadata": metadata,
                "similarity": float(similarity),
                "text": self.chunk_texts[chunk_id],
            }

            result["ranking_score"] = calculate_ranking_score(
                query,
                result,
            )

            results.append(result)

        results.sort(
            key=lambda item: item["ranking_score"],
            reverse=True,
        )

        return results[:top_k]


def main():

    parser = argparse.ArgumentParser(
        description="Search document embeddings semantically."
    )

    parser.add_argument(
        "--query",
        required=True,
        help="Search query",
    )

    parser.add_argument(
        "--top-k",
        type=int,
        default=3,
    )

    parser.add_argument(
        "--index",
        type=Path,
        default=DEFAULT_INDEX,
    )

    parser.add_argument(
        "--chunks",
        type=Path,
        default=DEFAULT_CHUNKS,
    )

    args = parser.parse_args()

    if args.top_k < 1:
        parser.error("--top-k must be at least 1")

    search_engine = SemanticSearch(
        args.index,
        args.chunks,
    )

    results = search_engine.search(
        args.query,
        args.top_k,
    )

    print(
        "\n========== SEMANTIC SEARCH RESULTS =========="
    )

    for rank, result in enumerate(results, start=1):

        metadata = result["metadata"]

        print(f"\n--- RESULT {rank} ---")

        print(
            f"Source: {metadata.get('source_file', 'Unknown')}"
        )

        print(
            f"Chunk: {metadata['chunk_id']}"
        )

        print(
            f"Similarity: {result['similarity']:.4f}"
        )

        print(
            f"Ranking score: {result['ranking_score']:.4f}"
        )

        print("\nText:")
        print(result["text"])


if __name__ == "__main__":
    main()
