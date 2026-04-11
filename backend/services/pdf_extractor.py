"""
PDF extraction service.

Uses pdfplumber as the primary extraction library to extract text and tables
from every page of an uploaded PDF. Page numbers are preserved as metadata
on every extracted element so the citation chain remains intact throughout
the pipeline.

Merged-cell handling: if a cell is None (result of a merged cell in the source
PDF), the last non-None value in that column is carried forward.
"""

import logging
from typing import Any

import pdfplumber

logger = logging.getLogger(__name__)


def _flatten_merged_cells(table: list[list[Any]]) -> list[list[Any]]:
    """
    Carries forward the last non-None value in each column to handle
    merged cells that pdfplumber renders as None.
    """
    if not table:
        return table

    num_cols = max(len(row) for row in table)
    last_values: list[Any] = [None] * num_cols
    result = []

    for row in table:
        # Pad short rows to full width
        padded = list(row) + [None] * (num_cols - len(row))
        filled = []
        for col_idx, cell in enumerate(padded):
            if cell is not None and str(cell).strip():
                last_values[col_idx] = cell
                filled.append(cell)
            else:
                filled.append(last_values[col_idx])
        result.append(filled)

    return result


def extract_document(file_path: str, document_name: str) -> dict:
    """
    Extract all text and tables from a PDF file.

    Args:
        file_path:     Absolute path to the PDF file on disk.
        document_name: Human-readable label used in citations (e.g., "Annual Report 2023").

    Returns:
        A dict keyed by document_name containing a list of page dicts:
        {
          "Annual Report 2023": [
            {
              "page_number": 1,
              "text": "...",
              "tables": [ [row, row, ...], ... ]
            },
            ...
          ]
        }
    """
    pages = []

    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_number = page.page_number
                try:
                    text = page.extract_text() or ""

                    raw_tables = page.extract_tables() or []
                    tables = [_flatten_merged_cells(t) for t in raw_tables if t]

                    pages.append(
                        {
                            "page_number": page_number,
                            "text": text.strip(),
                            "tables": tables,
                        }
                    )
                except Exception as exc:
                    logger.warning(
                        "Skipping page %d of '%s' due to extraction error: %s",
                        page_number,
                        document_name,
                        exc,
                    )
    except Exception as exc:
        logger.error("Failed to open PDF '%s': %s", file_path, exc)
        return {document_name: []}

    return {document_name: pages}


def extract_multiple_documents(file_paths: dict[str, str]) -> dict:
    """
    Extract text and tables from multiple PDFs.

    Args:
        file_paths: Dict mapping document_name -> absolute file path.
                    e.g., {"Annual Report 2023": "/tmp/.../annual_2023.pdf"}

    Returns:
        Merged dict of all extracted documents.
    """
    all_docs: dict = {}
    for doc_name, path in file_paths.items():
        extracted = extract_document(path, doc_name)
        all_docs.update(extracted)
    return all_docs


def get_full_text(extracted_doc: dict, document_name: str) -> str:
    """
    Concatenate all page texts from a single extracted document into one string,
    with page markers so the LLM can identify page numbers.
    """
    pages = extracted_doc.get(document_name, [])
    parts = []
    for page in pages:
        parts.append(f"\n--- Page {page['page_number']} ---\n{page['text']}")
        for table in page.get("tables", []):
            table_text = "\n".join(
                "\t".join(str(cell) if cell is not None else "" for cell in row)
                for row in table
            )
            parts.append(f"\n[TABLE on page {page['page_number']}]\n{table_text}")
    return "\n".join(parts)


def get_combined_text(all_docs: dict) -> str:
    """
    Concatenate text from all extracted documents into a single string,
    with document and page markers.
    """
    parts = []
    for doc_name, pages in all_docs.items():
        parts.append(f"\n\n=== DOCUMENT: {doc_name} ===")
        for page in pages:
            parts.append(f"\n--- Page {page['page_number']} ---\n{page['text']}")
            for table in page.get("tables", []):
                table_text = "\n".join(
                    "\t".join(str(cell) if cell is not None else "" for cell in row)
                    for row in table
                )
                parts.append(f"\n[TABLE on page {page['page_number']}]\n{table_text}")
    return "\n".join(parts)
