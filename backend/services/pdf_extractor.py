"""
PDF extraction service.

Uses pdfplumber as the primary extraction library to extract text and tables
from every page of an uploaded PDF. Page numbers are preserved as metadata
on every extracted element so the citation chain remains intact throughout
the pipeline.

For large documents (100+ pages, e.g. annual reports), a two-pass keyword
scoring approach selects only the most relevant pages — typically reducing
a 372-page report to ~40-60 pages in under 10 seconds.

Merged-cell handling: if a cell is None (result of a merged cell in the source
PDF), the last non-None value in that column is carried forward.
"""

import logging
from typing import Any

import pdfplumber

logger = logging.getLogger(__name__)

# Try to import PyMuPDF for fast text extraction in the scan pass
try:
    import fitz as _fitz  # PyMuPDF
except ImportError:
    _fitz = None

# ---------------------------------------------------------------------------
# Keyword relevance scoring for intelligent page selection
# ---------------------------------------------------------------------------

_FINANCIAL_KEYWORDS = [
    "revenue", "ebitda", "ebit", "net income", "net profit", "gross profit",
    "total assets", "total liabilities", "total equity", "shareholders equity",
    "cash flow", "interest expense", "interest income", "net interest",
    "earnings per share", "profit before tax", "profit after tax",
    "operating profit", "operating income", "cost of sales",
    "debt", "borrowing", "capital expenditure", "capex",
    "current assets", "current liabilities", "trade receivables",
    "trade payables", "inventory", "depreciation", "amortisation",
    "free cash flow", "working capital", "net debt", "gross margin",
    "return on equity", "roe", "return on assets", "roa",
    "balance sheet", "income statement", "cash flow statement",
    "financial statements", "consolidated",
]

_ESG_KEYWORDS = [
    "sustainable", "sustainability", "green", "emissions", "carbon",
    "taxonomy", "renewable", "climate", "esg", "environment",
    "net zero", "biodiversity", "circular economy", "social impact",
    "greenwashing", "scope 1", "scope 2", "scope 3", "tcfd",
    "green bond", "green loan", "sustainable finance",
]

_LOAN_KEYWORDS = [
    "covenant", "facility", "borrower", "lender", "repayment",
    "interest rate", "maturity", "drawdown", "prepayment",
    "loan agreement", "term loan", "revolving", "security",
    "event of default", "representations", "warranties",
    "undertakings", "indemnity", "governing law",
]

_ALL_KEYWORDS = _FINANCIAL_KEYWORDS + _ESG_KEYWORDS + _LOAN_KEYWORDS


def _score_page(text: str) -> int:
    """Score a page by counting keyword hits. Higher = more relevant."""
    text_lower = text.lower()
    return sum(1 for kw in _ALL_KEYWORDS if kw in text_lower)


# ---------------------------------------------------------------------------
# Merged-cell handling
# ---------------------------------------------------------------------------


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
    Extract text and tables from a PDF file using intelligent page selection.

    For short documents (≤60 pages, e.g. loan agreements): extracts everything.
    For large documents (>60 pages, e.g. annual reports): uses a two-pass
    keyword-scoring approach to select only the most relevant pages.

    Pass 1 — Fast scan: extract text from every page (no tables) and score
             each page by keyword relevance hits.
    Pass 2 — Selective extract: keep pages scoring ≥ threshold, sorted by
             page number (preserves document order). Extract tables only
             for kept pages if the kept set is small enough.

    Args:
        file_path:     Absolute path to the PDF file on disk.
        document_name: Human-readable label used in citations.

    Returns:
        A dict keyed by document_name containing a list of page dicts.
    """
    pages = []
    SMALL_DOC_LIMIT = 60       # extract everything for docs this size or smaller
    KEYWORD_THRESHOLD = 2      # minimum keyword hits to keep a page
    MAX_KEPT_PAGES = 80        # safety cap on kept pages
    TABLE_EXTRACT_LIMIT = 30   # only extract tables if kept pages ≤ this

    try:
        with pdfplumber.open(file_path) as pdf:
            total_pages = len(pdf.pages)

            if total_pages <= SMALL_DOC_LIMIT:
                # ── Small document: extract everything ──────────────────
                logger.info(
                    "'%s': %d pages — extracting all (small document).",
                    document_name, total_pages,
                )
                for page in pdf.pages:
                    page_number = page.page_number
                    try:
                        text = page.extract_text() or ""
                        raw_tables = page.extract_tables() or []
                        tables = [_flatten_merged_cells(t) for t in raw_tables if t]
                        pages.append({
                            "page_number": page_number,
                            "text": text.strip(),
                            "tables": tables,
                        })
                    except Exception as exc:
                        logger.warning(
                            "Skipping page %d of '%s': %s",
                            page_number, document_name, exc,
                        )
            else:
                # ── Large document: two-pass keyword scoring ────────────
                # Pass 1: fast text-only scan and score every page.
                # Use PyMuPDF if available (10-20x faster than pdfplumber for text).
                scored: list[tuple[int, int, str]] = []  # (page_index, score, text)

                if _fitz is not None:
                    # Fast path: PyMuPDF scan (all pages, ~5-10s for 300+ pages)
                    fitz_doc = _fitz.open(file_path)
                    for idx in range(len(fitz_doc)):
                        try:
                            text = fitz_doc[idx].get_text() or ""
                            score = _score_page(text)
                            scored.append((idx, score, text))
                        except Exception:
                            continue
                    fitz_doc.close()
                else:
                    # Fallback: pdfplumber scan (every 2nd page for huge docs)
                    step = 2 if total_pages > 150 else 1
                    for idx in range(0, total_pages, step):
                        try:
                            text = pdf.pages[idx].extract_text() or ""
                            score = _score_page(text)
                            scored.append((idx, score, text))
                        except Exception:
                            continue

                # Keep pages meeting threshold, capped at MAX_KEPT_PAGES
                # Always include first 5 pages (cover, highlights, contents)
                first_pages = {s[0] for s in scored[:5]}
                relevant = [
                    s for s in scored
                    if s[1] >= KEYWORD_THRESHOLD or s[0] in first_pages
                ]
                # Sort by page order, then cap
                relevant.sort(key=lambda s: s[0])
                relevant = relevant[:MAX_KEPT_PAGES]

                kept_indices = {s[0] for s in relevant}
                do_tables = len(relevant) <= TABLE_EXTRACT_LIMIT

                logger.info(
                    "'%s': %d pages total → %d relevant pages selected "
                    "(keyword threshold=%d, tables=%s).",
                    document_name, total_pages, len(relevant),
                    KEYWORD_THRESHOLD, "yes" if do_tables else "no",
                )

                # Pass 2: build output for kept pages
                for idx, score, text in relevant:
                    page_number = idx + 1  # 1-based
                    try:
                        if do_tables:
                            page_obj = pdf.pages[idx]
                            raw_tables = page_obj.extract_tables() or []
                            tables = [_flatten_merged_cells(t) for t in raw_tables if t]
                        else:
                            tables = []

                        pages.append({
                            "page_number": page_number,
                            "text": text.strip(),
                            "tables": tables,
                        })
                    except Exception as exc:
                        logger.warning(
                            "Skipping page %d of '%s': %s",
                            page_number, document_name, exc,
                        )

    except Exception as exc:
        logger.error("Failed to open PDF '%s': %s", file_path, exc)
        return {document_name: []}

    logger.info("'%s': extracted %d pages.", document_name, len(pages))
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
