
from pathlib import Path
from datetime import datetime, timezone
import argparse
import json
import os
import re
import shutil

import pymupdf
import pytesseract
from PIL import Image
from docx import Document


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_INPUT_DIR = PROJECT_ROOT / "datasets" / "raw" / "documents"

DEFAULT_OUTPUT_PATH = (
    PROJECT_ROOT
    / "datasets"
    / "processed"
    / "document_intelligence"
    / "extracted_documents.jsonl"
)

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".md"}

# These directories belong to separate knowledge pipelines.
EXCLUDED_DIRECTORIES = {"itsm_knowledge"}

WINDOWS_TESSERACT_PATH = Path(
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

OCR_LANGUAGE = "eng"
OCR_DPI = 300
MIN_NATIVE_TEXT_CHARACTERS = 20


def configure_tesseract():
    """Configure Tesseract for Windows or Linux."""

    custom_path = os.getenv("TESSERACT_CMD")

    if custom_path:
        executable = custom_path

    elif (
        os.name == "nt"
        and WINDOWS_TESSERACT_PATH.exists()
    ):
        executable = str(WINDOWS_TESSERACT_PATH)

    else:
        executable = shutil.which("tesseract") or "tesseract"

    executable_path = Path(executable)

    if (
        not executable_path.exists()
        and shutil.which(executable) is None
    ):
        raise RuntimeError(
            "Tesseract OCR executable was not found. "
            "Install Tesseract and ensure it is available on PATH, "
            "or configure the TESSERACT_CMD environment variable."
        )

    pytesseract.pytesseract.tesseract_cmd = executable

    return executable


def extract_page_with_ocr(page):
    configure_tesseract()

    scale = OCR_DPI / 72

    pixmap = page.get_pixmap(
        matrix=pymupdf.Matrix(scale, scale),
        alpha=False
    )

    image = Image.frombytes(
        "RGB",
        [pixmap.width, pixmap.height],
        pixmap.samples
    )

    return pytesseract.image_to_string(
        image,
        lang=OCR_LANGUAGE
    ).strip()


def extract_pdf(file_path):
    sections = []

    with pymupdf.open(file_path) as pdf:
        if pdf.is_encrypted:
            raise ValueError(
                "Encrypted PDF documents are not supported."
            )

        for page_number, page in enumerate(pdf, start=1):
            native_text = page.get_text("text").strip()

            if len(native_text) >= MIN_NATIVE_TEXT_CHARACTERS:
                extracted_text = native_text
                extraction_method = "native_text"
            else:
                ocr_text = extract_page_with_ocr(page)

                if ocr_text:
                    extracted_text = ocr_text
                    extraction_method = "ocr"
                else:
                    extracted_text = native_text
                    extraction_method = (
                        "native_text" if native_text else "ocr_empty"
                    )

            sections.append({
                "section_type": "page",
                "section_number": page_number,
                "text": extracted_text,
                "extraction_method": extraction_method
            })

    extracted_text = "\n\n".join(
        section["text"]
        for section in sections
        if section["text"]
    )

    return {
        "page_count": len(sections),
        "sections": sections,
        "extracted_text": extracted_text
    }


def extract_docx(file_path):
    document = Document(file_path)
    sections = []

    section_number = 0

    for paragraph in document.paragraphs:
        text = paragraph.text.strip()

        if text:
            section_number += 1
            sections.append({
                "section_type": "paragraph",
                "section_number": section_number,
                "text": text
            })

    for table_number, table in enumerate(document.tables, start=1):
        rows = []

        for row in table.rows:
            cells = [
                cell.text.strip()
                for cell in row.cells
            ]
            rows.append(cells)

        table_text = "\n".join(
            " | ".join(row)
            for row in rows
        )

        if table_text.strip():
            section_number += 1
            sections.append({
                "section_type": "table",
                "section_number": section_number,
                "table_number": table_number,
                "rows": rows,
                "text": table_text
            })

    extracted_text = "\n\n".join(
        section["text"]
        for section in sections
    )

    return {
        "page_count": None,
        "sections": sections,
        "extracted_text": extracted_text
    }


def extract_markdown(file_path):
    content = Path(file_path).read_text(
        encoding="utf-8-sig"
    ).strip()

    sections = []
    current_heading = "Document Introduction"
    current_level = 0
    current_lines = []
    section_number = 0

    def save_section():
        nonlocal section_number

        text = "\n".join(current_lines).strip()

        if text:
            section_number += 1

            sections.append({
                "section_type": (
                    "heading" if current_level > 0 else "paragraph"
                ),
                "section_number": section_number,
                "heading": current_heading,
                "heading_level": current_level,
                "text": (
                    f"{current_heading}\n{text}"
                    if current_level > 0
                    else text
                )
            })

    for line in content.splitlines():
        heading_match = re.match(
            r"^(#{1,6})\s+(.+?)\s*#*\s*$",
            line
        )

        if heading_match:
            save_section()
            current_level = len(heading_match.group(1))
            current_heading = heading_match.group(2).strip()
            current_lines = []
        else:
            current_lines.append(line)

    save_section()

    extracted_text = "\n\n".join(
        section["text"]
        for section in sections
    )

    return {
        "page_count": None,
        "sections": sections,
        "extracted_text": extracted_text
    }


def extract_document(file_path):
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    if not file_path.is_file():
        raise ValueError(f"Not a file: {file_path}")

    extension = file_path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported document format: {extension}"
        )

    file_size = file_path.stat().st_size

    if extension == ".pdf":
        extracted = extract_pdf(file_path)
        file_type = "pdf"
    elif extension == ".docx":
        extracted = extract_docx(file_path)
        file_type = "docx"
    else:
        extracted = extract_markdown(file_path)
        file_type = "markdown"

    return {
        "source_file": file_path.name,
        "source_path": str(file_path.resolve()),
        "file_type": file_type,
        "file_size_bytes": file_size,
        "modified_at": datetime.fromtimestamp(
            file_path.stat().st_mtime,
            tz=timezone.utc
        ).isoformat(),
        "extracted_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "page_count": extracted["page_count"],
        "section_count": len(extracted["sections"]),
        "sections": extracted["sections"],
        "extracted_text": extracted["extracted_text"],
        "character_count": len(extracted["extracted_text"]),
        "status": (
            "success"
            if extracted["extracted_text"].strip()
            else "empty"
        )
    }


def extract_directory(input_dir, output_path):
    input_dir = Path(input_dir)
    output_path = Path(output_path)

    if not input_dir.exists():
        raise FileNotFoundError(
            f"Input directory does not exist: {input_dir}"
        )

    if not input_dir.is_dir():
        raise NotADirectoryError(
            f"Input path is not a directory: {input_dir}"
        )

    files = sorted(
        file_path
        for file_path in input_dir.rglob("*")
        if file_path.is_file()
        and file_path.suffix.lower() in SUPPORTED_EXTENSIONS
        and not file_path.name.startswith("~$")
        and not (
            EXCLUDED_DIRECTORIES
            & set(file_path.relative_to(input_dir).parts[:-1])
        )
    )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    successful = 0
    empty = 0
    failed = 0

    with output_path.open("w", encoding="utf-8") as output_file:
        for file_path in files:
            try:
                result = extract_document(file_path)

                output_file.write(
                    json.dumps(result, ensure_ascii=False) + "\n"
                )

                if result["status"] == "success":
                    successful += 1
                else:
                    empty += 1

                print(
                    f"[{result['status'].upper()}] "
                    f"{file_path.name} | "
                    f"{result['character_count']} characters"
                )

            except Exception as error:
                failed += 1

                error_record = {
                    "source_file": file_path.name,
                    "source_path": str(file_path.resolve()),
                    "file_type": file_path.suffix.lower().lstrip("."),
                    "status": "failed",
                    "error": str(error)
                }

                output_file.write(
                    json.dumps(error_record, ensure_ascii=False) + "\n"
                )

                print(f"[FAILED] {file_path.name}: {error}")

    print("\n========== DOCUMENT EXTRACTION SUMMARY ==========")
    print(f"Documents discovered: {len(files)}")
    print(f"Successfully extracted: {successful}")
    print(f"Empty documents: {empty}")
    print(f"Failed documents: {failed}")
    print(f"Output: {output_path}")


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Extract PDF, DOCX and Markdown documents "
            "with OCR fallback for scanned PDF pages."
        )
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT_DIR,
        help="Directory containing supported documents."
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help="Output JSONL file path."
    )

    args = parser.parse_args()

    extract_directory(
        input_dir=args.input,
        output_path=args.output
    )


if __name__ == "__main__":
    main()
