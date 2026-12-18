
import argparse
import json
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_INDEX = (
    PROJECT_ROOT
    / "artifacts"
    / "embeddings"
    / "document_embeddings.npz"
)

DEFAULT_CHUNKS = (
    PROJECT_ROOT
    / "datasets"
    / "processed"
    / "document_intelligence"
    / "document_chunks.jsonl"
)

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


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

        data = np.load(index_path, allow_pickle=False)

        self.embeddings = data["embeddings"].astype(np.float32)
        self.metadata = json.loads(str(data["metadata"].item()))
        self.model_name = str(data["model_name"].item())

        if self.model_name != MODEL_NAME:
            raise ValueError(
                f"Index model mismatch: {self.model_name}"
            )

        if len(self.metadata) != len(self.embeddings):
            raise ValueError(
                "Embedding and metadata counts do not match."
            )

        self.chunk_texts = {}

        with chunks_path.open("r", encoding="utf-8") as file:
            for line in file:
                chunk = json.loads(line)
                self.chunk_texts[chunk["chunk_id"]] = chunk["text"]

        self.model = SentenceTransformer(self.model_name)

        print(f"Index loaded: {len(self.embeddings)} chunks")
        print(f"Embedding dimensions: {self.embeddings.shape[1]}")
        print(f"Chunk texts loaded: {len(self.chunk_texts)}")

    def search(self, query, top_k=3):

        query_embedding = self.model.encode(
            [query],
            normalize_embeddings=True,
            convert_to_numpy=True
        ).astype(np.float32)

        similarities = np.dot(
            self.embeddings,
            query_embedding[0]
        )

        top_indices = np.argsort(similarities)[::-1][:top_k]

        results = []

        for index in top_indices:

            metadata = self.metadata[index]
            chunk_id = metadata["chunk_id"]

            results.append({
                "metadata": metadata,
                "similarity": float(similarities[index]),
                "text": self.chunk_texts.get(
                    chunk_id,
                    "[Chunk text not found]"
                )
            })

        return results


def main():

    parser = argparse.ArgumentParser(
        description="Search document embeddings semantically."
    )

    parser.add_argument(
        "--query",
        required=True,
        help="Search query"
    )

    parser.add_argument(
        "--top-k",
        type=int,
        default=3
    )

    parser.add_argument(
        "--index",
        type=Path,
        default=DEFAULT_INDEX
    )

    parser.add_argument(
        "--chunks",
        type=Path,
        default=DEFAULT_CHUNKS
    )

    args = parser.parse_args()

    search_engine = SemanticSearch(
        args.index,
        args.chunks
    )

    results = search_engine.search(
        args.query,
        args.top_k
    )

    print("\n========== SEMANTIC SEARCH RESULTS ==========")

    for rank, result in enumerate(results, start=1):

        metadata = result["metadata"]

        print(f"\n--- RESULT {rank} ---")
        print(f"Source: {metadata.get('source_file', 'Unknown')}")
        print(f"Chunk: {metadata['chunk_id']}")
        print(f"Similarity: {result['similarity']:.4f}")
        print("\nText:")
        print(result["text"])


if __name__ == "__main__":
    main()
