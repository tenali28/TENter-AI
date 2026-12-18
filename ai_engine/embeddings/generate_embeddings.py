
from pathlib import Path
import argparse
import json

import numpy as np
from sentence_transformers import SentenceTransformer


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_INPUT_PATH = (
    PROJECT_ROOT
    / "datasets"
    / "processed"
    / "document_intelligence"
    / "document_chunks.jsonl"
)

DEFAULT_OUTPUT_PATH = (
    PROJECT_ROOT
    / "artifacts"
    / "embeddings"
    / "document_embeddings.npz"
)

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
BATCH_SIZE = 32


def load_chunks(input_path):
    chunks = []

    with Path(input_path).open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                chunk = json.loads(line)
            except json.JSONDecodeError as error:
                print(
                    f"[WARNING] Invalid JSON at line {line_number}: {error}"
                )
                continue

            text = chunk.get("text", "").strip()

            if not text:
                continue

            chunk["text"] = text
            chunks.append(chunk)

    return chunks


def generate_embeddings(chunks, model_name, batch_size):
    texts = [
        chunk["text"]
        for chunk in chunks
    ]

    model = SentenceTransformer(model_name)

    embeddings = model.encode(
        texts,
        batch_size=batch_size,
        show_progress_bar=True,
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    return np.asarray(embeddings, dtype=np.float32)


def save_embeddings(output_path, embeddings, chunks, model_name):
    output_path = Path(output_path)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    metadata = [
        {
            key: value
            for key, value in chunk.items()
            if key != "text"
        }
        for chunk in chunks
    ]

    np.savez_compressed(
        output_path,
        embeddings=embeddings,
        metadata=np.array(
            json.dumps(metadata, ensure_ascii=False)
        ),
        model_name=np.array(model_name)
    )


def main():
    parser = argparse.ArgumentParser(
        description="Generate semantic embeddings for document chunks."
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT_PATH
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH
    )

    parser.add_argument(
        "--model",
        type=str,
        default=MODEL_NAME
    )

    parser.add_argument(
        "--batch-size",
        type=int,
        default=BATCH_SIZE
    )

    args = parser.parse_args()

    if args.batch_size <= 0:
        parser.error("Batch size must be greater than zero.")

    print("\n========== LOADING DOCUMENT CHUNKS ==========")

    chunks = load_chunks(args.input)

    if not chunks:
        raise ValueError(
            "No valid document chunks found. "
            "Run document chunking first."
        )

    print(f"Chunks loaded: {len(chunks)}")
    print(f"Embedding model: {args.model}")

    print("\n========== GENERATING EMBEDDINGS ==========")

    embeddings = generate_embeddings(
        chunks,
        args.model,
        args.batch_size
    )

    if embeddings.ndim != 2:
        raise ValueError("Expected a two-dimensional embedding matrix.")

    if embeddings.shape[0] != len(chunks):
        raise ValueError(
            "Embedding count does not match the number of chunks."
        )

    if not np.isfinite(embeddings).all():
        raise ValueError("Embeddings contain invalid numerical values.")

    save_embeddings(
        args.output,
        embeddings,
        chunks,
        args.model
    )

    print("\n========== EMBEDDING SUMMARY ==========")
    print(f"Chunks embedded: {len(chunks)}")
    print(f"Embedding dimensions: {embeddings.shape[1]}")
    print(f"Embedding matrix shape: {embeddings.shape}")
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()
