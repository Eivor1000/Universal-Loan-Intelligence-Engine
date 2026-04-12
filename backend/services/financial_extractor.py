"""
Financial data extractor using the Anthropic Claude API.

Extracts up to 19 financial metrics per fiscal year from the combined text of
all uploaded documents (annual reports, management accounts, supplementary
financials).  Every extracted value carries a mandatory source citation
(page number, exact line-item label, document name) so that downstream
analysts can independently verify each figure.

Design decisions:
  - Metric definitions are injected verbatim from metric_dictionary.py so that
    the LLM applies the same definitions regardless of how each company labels
    its own line items.
  - Only figures explicitly stated in the provided text are extracted.
    The model is instructed never to estimate or interpolate.
  - A single call extracts all available years to keep latency low.
  - The raw JSON response is validated through Pydantic models before use.
"""

import json
import logging
import os
import re
import time
from typing import Optional

from groq import Groq
import groq as groq_module

from constants.metric_dictionary import get_metric_definitions_prompt
from models.financial_schema import ExtractedFinancials, MetricValue, YearlyFinancials

logger = logging.getLogger(__name__)

_GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
_MAX_TOKENS_EXTRACTION = 4000

# ---------------------------------------------------------------------------
# Prompt templates
# ---------------------------------------------------------------------------

_SYSTEM_PROMPT = (
    "You are a senior credit analyst at a commercial bank. "
    "Your task is to extract financial metrics from corporate documents with "
    "absolute precision. You must:\n"
    "1. Only extract figures that are explicitly printed in the provided text.\n"
    "2. Include the exact page number and the exact line-item label as stated in "
    "   the document for every figure you extract.\n"
    "3. Never estimate, interpolate, infer, or compute derived figures unless "
    "   the derivation formula is stated in the metric definition AND both "
    "   component figures are also present in the text.\n"
    "4. If a metric cannot be found, output null for that field — never guess.\n"
    "5. All monetary values must be in the same currency unit "
    "   (e.g. millions GBP). State the unit in the top-level currency field.\n"
    "6. Output strictly valid JSON. Do not include any explanation outside the JSON."
)

_USER_TEMPLATE = """\
{metric_definitions}

---

DOCUMENTS PROVIDED:
{document_names}

---

DOCUMENT TEXT:
{combined_text}

---

EXTRACTION INSTRUCTIONS:
Extract every financial metric listed in the definitions above for EACH fiscal year
you can identify in the document text (typically labelled by year-end date or
reporting year, e.g. "FY2023", "Year ended 31 March 2023", etc.).

Return a single JSON object with this exact structure:
{{
  "company_name": "<name of the borrowing entity, or null>",
  "currency": "<three-letter ISO currency code, e.g. GBP>",
  "sector": "<industry sector, e.g. Manufacturing, or null>",
  "years": {{
    "<YYYY>": {{
      "revenue":                    {{ "value": <number|null>, "currency": "<ISO>|null", "page": <int|null>, "line_item_label": "<exact label|null>", "document": "<doc name|null>", "note": "<note|null>" }},
      "ebitda":                     {{ ... }},
      "ebit":                       {{ ... }},
      "net_profit_after_tax":       {{ ... }},
      "gross_profit":               {{ ... }},
      "total_financial_debt":       {{ ... }},
      "cash_and_equivalents":       {{ ... }},
      "net_debt":                   {{ ... }},
      "interest_expense":           {{ ... }},
      "capital_expenditure":        {{ ... }},
      "cash_flow_from_operations":  {{ ... }},
      "free_cash_flow":             {{ ... }},
      "current_assets":             {{ ... }},
      "current_liabilities":        {{ ... }},
      "trade_receivables":          {{ ... }},
      "inventory":                  {{ ... }},
      "trade_payables":             {{ ... }},
      "depreciation_and_amortisation": {{ ... }},
      "cost_of_goods_sold":         {{ ... }}
    }}
  }},
  "extraction_errors": ["<any issues or ambiguities encountered>"]
}}

Each metric field must use the exact structure shown — with "value", "currency",
"page", "line_item_label", "document", and "note" keys.
Use null for any field that cannot be determined.
Do not add extra keys or commentary outside the JSON object.
"""


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_FINANCIAL_SCAN_KEYWORDS = [
    "revenue", "ebitda", "ebit", "net income", "net profit", "gross profit",
    "total assets", "total liabilities", "total equity", "cash flow",
    "interest expense", "earnings per share", "profit before tax",
    "operating profit", "cost of sales", "debt", "capital expenditure",
    "current assets", "current liabilities", "trade receivables",
    "trade payables", "inventory", "depreciation", "free cash flow",
    "net debt", "balance sheet", "income statement", "financial statements",
    "consolidated statement", "profit and loss",
]


def _select_financial_text(combined_text: str, max_chars: int = 20_000) -> str:
    """Pick the most financially-relevant sections from the combined text.

    Instead of naively slicing the first N characters (which are often cover
    pages and table of contents), we score 2000-char windows by keyword hits
    and return the highest-scoring ones in document order.
    """
    if len(combined_text) <= max_chars:
        return combined_text

    chunk_size = 2000
    scored: list[tuple[int, int, str]] = []
    text_lower = combined_text.lower()

    for start in range(0, len(combined_text), chunk_size):
        window = combined_text[start : start + chunk_size]
        window_lower = text_lower[start : start + chunk_size]
        score = sum(1 for kw in _FINANCIAL_SCAN_KEYWORDS if kw in window_lower)
        scored.append((score, start, window))

    # Sort by score descending, keep top chunks that fit in budget
    scored.sort(key=lambda x: x[0], reverse=True)
    selected: list[tuple[int, str]] = []
    total = 0
    for score, start, chunk in scored:
        if score == 0:
            break
        if total + len(chunk) > max_chars:
            break
        selected.append((start, chunk))
        total += len(chunk)

    if not selected:
        return combined_text[:max_chars]

    # Re-sort by document position to maintain reading order
    selected.sort(key=lambda x: x[0])
    return "\n...\n".join(chunk for _, chunk in selected)


def _build_user_prompt(combined_text: str, document_names: list[str]) -> str:
    """Assemble the full user-turn prompt."""
    doc_list = "\n".join(f"  - {n}" for n in document_names)
    text_snippet = _select_financial_text(combined_text, max_chars=20_000)
    return _USER_TEMPLATE.format(
        metric_definitions=get_metric_definitions_prompt(),
        document_names=doc_list,
        combined_text=text_snippet,
    )


def _parse_json_response(raw: str) -> dict:
    """
    Extract the first JSON object from the model's response.
    The model is instructed to output only JSON, but occasionally it wraps
    the output in a markdown code fence — strip that if present.
    """
    # Strip markdown fences
    cleaned = re.sub(r"^```(?:json)?\s*", "", raw.strip(), flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned.strip())
    return json.loads(cleaned)


def _metric_value_from_dict(data: Optional[dict]) -> Optional[MetricValue]:
    """Convert a raw dict from the LLM response into a MetricValue, or None."""
    if data is None:
        return None
    if not isinstance(data, dict):
        return None
    # If every meaningful field is null/None, treat as absent
    if data.get("value") is None and data.get("note") is None:
        return MetricValue(**{k: v for k, v in data.items() if k in MetricValue.model_fields})
    return MetricValue(**{k: v for k, v in data.items() if k in MetricValue.model_fields})


_YEARLY_METRIC_KEYS = list(YearlyFinancials.model_fields.keys())


def _yearly_financials_from_dict(year_data: dict) -> YearlyFinancials:
    """Build a YearlyFinancials instance from the raw LLM year dict."""
    kwargs = {}
    for key in _YEARLY_METRIC_KEYS:
        raw = year_data.get(key)
        kwargs[key] = _metric_value_from_dict(raw) if isinstance(raw, dict) else None
    return YearlyFinancials(**kwargs)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def extract_financials(
    combined_text: str,
    document_names: list[str],
) -> ExtractedFinancials:
    """
    Extract structured financial data from combined document text via Claude.

    Args:
        combined_text:  Full concatenated text of all uploaded documents.
        document_names: Human-readable names used for source attribution in citations.

    Returns:
        ExtractedFinancials — validated Pydantic model with per-year metrics.
        On any extraction error, partial results are returned with errors logged
        in `extraction_errors`.
    """
    api_key = os.environ.get("GROQ_API_KEY", "")
    if not api_key:
        raise EnvironmentError("GROQ_API_KEY is not set.")

    client = Groq(api_key=api_key)
    user_prompt = _build_user_prompt(combined_text, document_names)

    logger.info(
        "Calling Groq %s for financial extraction (%d chars input)",
        _GROQ_MODEL,
        len(user_prompt),
    )

    errors: list[str] = []
    raw_response = ""

    for attempt in range(3):
        try:
            response = client.chat.completions.create(
                model=_GROQ_MODEL,
                max_tokens=_MAX_TOKENS_EXTRACTION,
                messages=[
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
            )
            raw_response = response.choices[0].message.content
            logger.debug("Raw extraction response (first 500 chars): %s", raw_response[:500])
            break
        except groq_module.RateLimitError as exc:
            wait = 5 * (attempt + 1)
            logger.warning("Groq rate limit hit (attempt %d/3), retrying in %ds: %s", attempt + 1, wait, exc)
            time.sleep(wait)
        except groq_module.APIError as exc:
            logger.error("Groq API error during financial extraction: %s", exc)
            return ExtractedFinancials(years={}, extraction_errors=[f"API error: {exc}"])
    else:
        return ExtractedFinancials(years={}, extraction_errors=["Rate limit exceeded after 3 retries."])

    # --- Parse and validate JSON response ---
    try:
        payload = _parse_json_response(raw_response)
    except (json.JSONDecodeError, ValueError) as exc:
        logger.error("Failed to parse Claude JSON response: %s", exc)
        return ExtractedFinancials(
            years={},
            extraction_errors=[f"JSON parse error: {exc}", f"Raw (first 500): {raw_response[:500]}"],
        )

    raw_errors = payload.get("extraction_errors", [])
    if isinstance(raw_errors, list):
        errors.extend(str(e) for e in raw_errors)

    years_data = payload.get("years", {})
    if not isinstance(years_data, dict):
        errors.append("Response 'years' key is not a dict; no data extracted.")
        return ExtractedFinancials(years={}, extraction_errors=errors)

    built_years: dict[str, YearlyFinancials] = {}
    for yr_label, yr_data in years_data.items():
        if not isinstance(yr_data, dict):
            errors.append(f"Year '{yr_label}' data is not a dict — skipped.")
            continue
        try:
            built_years[str(yr_label)] = _yearly_financials_from_dict(yr_data)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"Year '{yr_label}' parse error: {exc}")

    if not built_years:
        errors.append("No year data could be parsed from the response.")

    logger.info(
        "Financial extraction complete: %d year(s) extracted, %d error(s)",
        len(built_years),
        len(errors),
    )

    return ExtractedFinancials(
        years=built_years,
        company_name=payload.get("company_name"),
        currency=payload.get("currency"),
        sector=payload.get("sector"),
        extraction_errors=errors,
    )
