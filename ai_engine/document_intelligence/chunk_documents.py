
from pathlib import Path
import argparse
import json


PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_PATH = (
    PROJECT_ROOT
    / "datasets"
    / "processed"
    / "document_intelligence"
    / "extracted_documents.jsonl"
)

OUTPUT_PATH = (
    PROJECT_ROOT
    / "datasets"
    / "processed"
    / "document_intelligence"
    / "document_chunks.jsonl"
)

DEFAULT_CHUNK_SIZE = 1000
DEFAULT_OVERLAP = 150


def load_documents(input_path):
    documents = []

    with Path(input_path).open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                documents.append(json.loads(line))
            except json.JSONDecodeError as error:
                print(
                    f"[WARNING] Invalid JSON on line {line_number}: {error}"
                )

    return documents


def find_chunk_end(text, start, chunk_size):
    proposed_end = min(start + chunk_size, len(text))

    if proposed_end == len(text):
        return proposed_end

    minimum_end = start + int(chunk_size * 0.6)

    boundary_positions = [
        text.rfind("\n\n", start, proposed_end),
        text.rfind("\n", start, proposed_end),
        text.rfind(". ", start, proposed_end),
        text.rfind("? ", start, proposed_end),
        text.rfind("! ", start, proposed_end),
    ]

    valid_positions = [
        position
        for position in boundary_positions
        if position >= minimum_end
    ]

    if valid_positions:
        return max(valid_positions) + 1

    return proposed_end


def create_text_chunks(text, chunk_size, overlap):
    chunks = []

    if not text.strip():
        return chunks

    start = 0
    text_length = len(text)

    while start < text_length:
        end = find_chunk_end(
            text,
            start,
            chunk_size
        )

        chunk_text = text[start:end].strip()

        if chunk_text:
            chunks.append({
                "start": start,
                "end": end,
                "text": chunk_text
            })

        if end >= text_length:
            break

        next_start = end - overlap

        if next_start <= start:
            next_start = end

        start = next_start

    return chunks


def get_source_sections(sections, chunk_start, chunk_end):
    source_sections = []
    current_position = 0

    for section in sections:
        section_text = section.get("text", "")

        section_start = current_position
        section_end = section_start + len(section_text)

        if (
            section_start < chunk_end
            and section_end > chunk_start
        ):
            source_sections.append(
                section.get("section_number")
            )

        current_position = section_end + 2

    return source_sections


def process_document(document, chunk_size, overlap):
    extracted_text = document.get("extracted_text", "")

    text_chunks = create_text_chunks(
        extracted_text,
        chunk_size,
        overlap
    )

    output_chunks = []

    for index, chunk in enumerate(text_chunks, start=1):
        source_sections = get_source_sections(
            document.get("sections", []),
            chunk["start"],
            chunk["end"]
        )

        output_chunks.append({
            "chunk_id": (
                f"{document['source_file']}::{index:04d}"
            ),
            "source_file": document["source_file"],
            "source_path": document.get("source_path"),
            "file_type": document.get("file_type"),
            "chunk_index": index,
            "start_character": chunk["start"],
            "end_character": chunk["end"],
            "character_count": len(chunk["text"]),
            "source_sections": source_sections,
            "text": chunk["text"]
        })

    return output_chunks


def main():
    parser = argparse.ArgumentParser(
        description="Split extracted documents into overlapping text chunks."
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=INPUT_PATH
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=OUTPUT_PATH
    )

    parser.add_argument(
        "--chunk-size",
        type=int,
        default=DEFAULT_CHUNK_SIZE
    )

    parser.add_argument(
        "--overlap",
        type=int,
        default=DEFAULT_OVERLAP
    )

    args = parser.parse_args()

    if args.chunk_size <= 0:
        parser.error("Chunk size must be greater than zero.")

    if args.overlap < 0 or args.overlap >= args.chunk_size:
        parser.error(
            "Overlap must be non-negative and smaller than chunk size."
        )

    documents = load_documents(args.input)

    args.output.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    total_chunks = 0
    processed_documents = 0
    skipped_documents = 0

    with args.output.open("w", encoding="utf-8") as output_file:
        for document in documents:
            if document.get("status") != "success":
                skipped_documents += 1
                continue

            chunks = process_document(
                document,
                args.chunk_size,
                args.overlap
            )

            if not chunks:
                skipped_documents += 1
                continue

            for chunk in chunks:
                output_file.write(
                    json.dumps(
                        chunk,
                        ensure_ascii=False
                    ) + "\n"
                )

            processed_documents += 1
            total_chunks += len(chunks)

            print(
                f"[CHUNKED] {document['source_file']} | "
                f"{len(chunks)} chunks"
            )

    print("\n========== DOCUMENT CHUNKING SUMMARY ==========")
    print(f"Documents loaded: {len(documents)}")
    print(f"Documents processed: {processed_documents}")
    print(f"Documents skipped: {skipped_documents}")
    print(f"Total chunks created: {total_chunks}")
    print(f"Chunk size: {args.chunk_size}")
    print(f"Overlap: {args.overlap}")
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()
