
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


def split_into_blocks(text):
    return [
        block.strip()
        for block in text.split("\n\n")
        if block.strip()
    ]


def is_markdown_table(lines):
    return (
        len(lines) >= 2
        and "|" in lines[0]
        and "|" in lines[1]
        and all(
            character in "|-: "
            for character in lines[1]
        )
    )


def split_markdown_table(lines, chunk_size):
    header = lines[:2]
    rows = lines[2:]

    header_text = "\n".join(header)

    if len(header_text) >= chunk_size:
        return split_oversized_lines(lines, chunk_size, 0)

    chunks = []
    current_rows = []
    current_length = len(header_text) + 1

    for row in rows:
        row_length = len(row) + 1

        if current_rows and current_length + row_length > chunk_size:
            chunks.append(
                header_text + "\n" + "\n".join(current_rows)
            )

            current_rows = []
            current_length = len(header_text) + 1

        current_rows.append(row)
        current_length += row_length

    if current_rows:
        chunks.append(
            header_text + "\n" + "\n".join(current_rows)
        )

    return chunks


def split_oversized_lines(lines, chunk_size, overlap):
    chunks = []
    current_lines = []
    current_length = 0

    for line in lines:
        line_length = len(line) + 1

        if current_lines and current_length + line_length > chunk_size:
            chunks.append("\n".join(current_lines))

            overlap_lines = []
            overlap_length = 0

            for previous_line in reversed(current_lines):
                if overlap_length + len(previous_line) + 1 > overlap:
                    break

                overlap_lines.insert(0, previous_line)
                overlap_length += len(previous_line) + 1

            current_lines = overlap_lines
            current_length = overlap_length

        current_lines.append(line)
        current_length += line_length

    if current_lines:
        chunks.append("\n".join(current_lines))

    return chunks


def split_oversized_block(block, chunk_size, overlap):
    lines = block.splitlines()

    if is_markdown_table(lines):
        return split_markdown_table(lines, chunk_size)

    return split_oversized_lines(
        lines,
        chunk_size,
        overlap
    )


def create_text_chunks(text, chunk_size, overlap):
    chunks = []

    if not text.strip():
        return chunks

    blocks = split_into_blocks(text)
    current_blocks = []
    current_length = 0

    for block in blocks:
        block_length = len(block)

        if block_length > chunk_size:
            if current_blocks:
                chunks.append("\n\n".join(current_blocks))
                current_blocks = []
                current_length = 0

            chunks.extend(
                split_oversized_block(
                    block,
                    chunk_size,
                    overlap
                )
            )
            continue

        if (
            current_blocks
            and current_length + block_length + 2 > chunk_size
        ):
            chunks.append("\n\n".join(current_blocks))

            previous_text = chunks[-1]
            overlap_text = previous_text[-overlap:] if overlap else ""

            current_blocks = [overlap_text] if overlap_text else []
            current_length = len(overlap_text)

        current_blocks.append(block)
        current_length += block_length + 2

    if current_blocks:
        chunks.append("\n\n".join(current_blocks))

    return [
        chunk.strip()
        for chunk in chunks
        if chunk.strip()
    ]


def process_document(document, chunk_size, overlap):
    sections = document.get("sections", [])
    section_chunks = []

    if sections:
        for section in sections:
            section_text = section.get("text", "")

            if not section_text.strip():
                continue

            for chunk_text in create_text_chunks(
                section_text,
                chunk_size,
                overlap
            ):
                section_chunks.append({
                    "text": chunk_text,
                    "source_sections": [
                        section.get("section_number")
                    ]
                })
    else:
        for chunk_text in create_text_chunks(
            document.get("extracted_text", ""),
            chunk_size,
            overlap
        ):
            section_chunks.append({
                "text": chunk_text,
                "source_sections": []
            })

    output_chunks = []

    for index, chunk in enumerate(section_chunks, start=1):
        chunk_text = chunk["text"]

        output_chunks.append({
            "chunk_id": (
                f"{document['source_file']}::{index:04d}"
            ),
            "source_file": document["source_file"],
            "source_path": document.get("source_path"),
            "file_type": document.get("file_type"),
            "chunk_index": index,
            "character_count": len(chunk_text),
            "source_sections": chunk["source_sections"],
            "text": chunk_text
        })

    return output_chunks


def main():
    parser = argparse.ArgumentParser(
        description="Split extracted documents into section-aware text chunks."
    )

    parser.add_argument("--input", type=Path, default=INPUT_PATH)
    parser.add_argument("--output", type=Path, default=OUTPUT_PATH)
    parser.add_argument("--chunk-size", type=int, default=DEFAULT_CHUNK_SIZE)
    parser.add_argument("--overlap", type=int, default=DEFAULT_OVERLAP)

    parser.add_argument(
        "--include-files",
        nargs="+",
        default=None,
        metavar="FILENAME",
        help="Only process the specified source filenames."
    )

    args = parser.parse_args()

    if args.chunk_size <= 0:
        parser.error("Chunk size must be greater than zero.")

    if args.overlap < 0 or args.overlap >= args.chunk_size:
        parser.error(
            "Overlap must be non-negative and smaller than chunk size."
        )

    documents = load_documents(args.input)

    if args.include_files:
        requested_files = set(args.include_files)

        available_files = {
            document.get("source_file")
            for document in documents
        }

        missing_files = requested_files - available_files

        if missing_files:
            parser.error(
                "Requested source files not found: "
                + ", ".join(sorted(missing_files))
            )

        documents = [
            document
            for document in documents
            if document.get("source_file") in requested_files
        ]

    output_chunks = []
    processed_documents = 0
    skipped_documents = 0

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

        output_chunks.extend(chunks)
        processed_documents += 1

        print(
            f"[CHUNKED] {document['source_file']} | "
            f"{len(chunks)} chunks"
        )

    args.output.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with args.output.open("w", encoding="utf-8") as output_file:
        for chunk in output_chunks:
            output_file.write(
                json.dumps(chunk, ensure_ascii=False) + "\n"
            )

    print("\n========== DOCUMENT CHUNKING SUMMARY ==========")
    print(f"Documents selected: {len(documents)}")
    print(f"Documents processed: {processed_documents}")
    print(f"Documents skipped: {skipped_documents}")
    print(f"Total chunks created: {len(output_chunks)}")
    print(f"Chunk size: {args.chunk_size}")
    print(f"Overlap: {args.overlap}")
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()
