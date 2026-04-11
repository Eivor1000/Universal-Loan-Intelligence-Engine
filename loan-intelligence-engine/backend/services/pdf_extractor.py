"""
PDF text and table extraction using pdfplumber.
Every extracted element carries page-number metadata.
"""
import pdfplumber
from pathlib import Path
from typing import List, Dict, Any


def extract_document(file_path: str) -> Dict[str, Any]:
    """
    Extract full text and tables from a single PDF.
    Returns a dict with:
      - filename: str
      - pages: list of {page_num, text, tables}
      - full_text: concatenated text with page markers
    """
    path = Path(file_path)
    pages_data = []
    full_text_parts = []

    with pdfplumber.open(file_path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            tables = page.extract_tables() or []

            # Convert table cells to strings
            clean_tables = []
            for table in tables:
                clean_table = [
                    [str(cell) if cell is not None else "" for cell in row]
                    for row in table
                ]
                clean_tables.append(clean_table)

            pages_data.append({
                "page_num": i,
                "text": text,
                "tables": clean_tables,
            })
            full_text_parts.append(f"[Page {i}]\n{text}")

    return {
        "filename": path.name,
        "filepath": str(path),
        "pages": pages_data,
        "full_text": "\n\n".join(full_text_parts),
        "page_count": len(pages_data),
    }


def extract_all_documents(file_paths: List[str]) -> List[Dict[str, Any]]:
    """Extract text from all provided PDF paths."""
    documents = []
    for fp in file_paths:
        try:
            doc = extract_document(fp)
            documents.append(doc)
        except Exception as exc:
            documents.append({
                "filename": Path(fp).name,
                "filepath": fp,
                "pages": [],
                "full_text": "",
                "page_count": 0,
                "error": str(exc),
            })
    return documents
