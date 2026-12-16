
import io
import re
from pathlib import Path

import pymupdf


ALLOWED_EXTENSIONS = {
    ".pdf",
    ".txt"
}


def validate_document(
    filename: str,
    file_content: bytes
) -> str:

    if not filename or not filename.strip():
        raise ValueError("Filename cannot be empty.")

    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Only PDF and TXT documents are supported.")

    if not file_content:
        raise ValueError("The uploaded document is empty.")

    if extension == ".pdf" and not file_content.startswith(b"%PDF-"):
        raise ValueError("The uploaded file is not a valid PDF.")

    if extension == ".txt":
        try:
            file_content.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise ValueError("The TXT document must use UTF-8 encoding.")

    return extension


def extract_document_text(
    file_content: bytes,
    extension: str
) -> str:

    if extension == ".txt":
        text = file_content.decode("utf-8-sig")

    elif extension == ".pdf":
        try:
            with pymupdf.open(
                stream=file_content,
                filetype="pdf"
            ) as document:

                if document.is_encrypted:
                    raise ValueError(
                        "Password-protected PDFs are not supported."
                    )

                text = "\n".join(
                    page.get_text("text")
                    for page in document
                )

        except ValueError:
            raise

        except Exception:
            raise ValueError("Unable to extract text from this PDF.")

    else:
        raise ValueError("Unsupported document type.")

    cleaned_text = preprocess_document_text(text)

    if not cleaned_text:
        raise ValueError(
            "No readable text was found in the document."
        )

    return cleaned_text


def preprocess_document_text(text: str) -> str:

    text = text.replace("\x00", "")

    text = re.sub(
        r"[ \t]+",
        " ",
        text
    )

    text = re.sub(
        r"\n{3,}",
        "\n\n",
        text
    )

    return text.strip()
