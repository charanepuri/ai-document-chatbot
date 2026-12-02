import csv
import io
import json
from pathlib import Path

import pymupdf
from docx import Document as DocxDocument


class DocumentProcessingError(Exception):
    """Raised when a document cannot be processed."""


TEXT_EXTENSIONS = {
    ".txt",
    ".md",
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".html",
    ".css",
    ".json",
    ".xml",
    ".yaml",
    ".yml",
    ".sql",
    ".csv",
    ".log",
}


def extract_pdf_text(file_path):
    """Extract text from a PDF file."""

    text_parts = []

    try:
        with pymupdf.open(file_path) as pdf:
            for page in pdf:
                page_text = page.get_text()

                if page_text.strip():
                    text_parts.append(page_text)

    except Exception as exc:
        raise DocumentProcessingError(
            "Unable to read the PDF file."
        ) from exc

    return "\n\n".join(text_parts)


def extract_docx_text(file_path):
    """Extract text from paragraphs and tables in a DOCX file."""

    try:
        document = DocxDocument(file_path)

        parts = [
            paragraph.text.strip()
            for paragraph in document.paragraphs
            if paragraph.text.strip()
        ]

        for table in document.tables:
            for row in table.rows:
                seen_cells = set()
                row_cells = []
                for cell in row.cells:
                    if cell._tc in seen_cells:
                        continue
                    seen_cells.add(cell._tc)
                    cell_text = cell.text.strip()
                    if cell_text:
                        row_cells.append(cell_text)
                if row_cells:
                    parts.append(" | ".join(row_cells))

        return "\n\n".join(parts)

    except Exception as exc:
        raise DocumentProcessingError(
            "Unable to read the DOCX file."
        ) from exc


def extract_text_file(file_path):
    """Extract text from a normal text-based file."""

    encodings = [
        "utf-8",
        "utf-8-sig",
        "cp1252",
        "latin-1",
    ]

    for encoding in encodings:
        try:
            with open(
                file_path,
                "r",
                encoding=encoding,
            ) as file:
                return file.read()

        except UnicodeDecodeError:
            continue

    raise DocumentProcessingError(
        "Unable to decode the text file."
    )


def extract_json_text(file_path):
    """Extract readable text from a JSON file."""

    try:
        with open(
            file_path,
            "r",
            encoding="utf-8",
        ) as file:
            data = json.load(file)

        return json.dumps(
            data,
            indent=2,
            ensure_ascii=False,
        )

    except Exception as exc:
        raise DocumentProcessingError(
            "Unable to read the JSON file."
        ) from exc


def extract_csv_text(file_path):
    """Extract readable text from a CSV file."""

    try:
        rows = []

        with open(
            file_path,
            "r",
            encoding="utf-8-sig",
            newline="",
        ) as file:

            reader = csv.reader(file)

            for row in reader:
                rows.append(" | ".join(row))

        return "\n".join(rows)

    except Exception as exc:
        raise DocumentProcessingError(
            "Unable to read the CSV file."
        ) from exc


def extract_document_text(file_path):
    """
    Detect the file type and extract its text.
    """

    extension = Path(file_path).suffix.lower()

    if extension == ".pdf":
        return extract_pdf_text(file_path)

    if extension == ".docx":
        return extract_docx_text(file_path)

    if extension == ".json":
        return extract_json_text(file_path)

    if extension == ".csv":
        return extract_csv_text(file_path)

    if extension in TEXT_EXTENSIONS:
        return extract_text_file(file_path)

    raise DocumentProcessingError(
        f"Unsupported file type: {extension or 'unknown'}"
    )