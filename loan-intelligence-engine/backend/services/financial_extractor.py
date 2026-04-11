"""
LLM-based extraction of 18 defined financial metrics across up to 3 reporting years.
Every value must be accompanied by a page citation; values that cannot be cited are null.
"""
import os
import json
import re
from typing import List, Dict, Any

import anthropic

from constants.metric_dictionary import METRIC_DEFINITIONS

_client = None


def get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    return _client


EXTRACTION_SYSTEM_PROMPT = """You are a financial data extraction specialist for NatWest credit analysis.

You will be given the full text of one or more annual report PDFs (with page numbers marked).
Extract the 18 financial metrics defined below for EACH reporting year present in the documents.

METRIC DEFINITIONS (use these exact semantic meanings regardless of how the company labels figures):
{metric_definitions}

RULES:
1. Extract values for up to 3 years. If fewer years are present, extract what is available.
2. For every extracted value you MUST provide: value (numeric, in millions GBP/USD/EUR as reported),
   currency, page_number, section_name (e.g. "Income Statement"), and document_filename.
3. If a metric cannot be found with a verifiable page citation, set its value to null and omit citations.
4. Do NOT estimate, interpolate, or calculate values — only extract explicitly stated figures.
5. Return ONLY valid JSON in the exact schema specified. No prose, no markdown fences.

OUTPUT SCHEMA:
{{
  "years": ["2021", "2022", "2023"],
  "metrics": {{
    "<METRIC_NAME>": {{
      "<YEAR>": {{
        "value": <number or null>,
        "currency": "<string or null>",
        "page_number": <int or null>,
        "section_name": "<string or null>",
        "document_filename": "<string or null>"
      }}
    }}
  }}
}}
"""


async def extract_financial_data(documents: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Extract 18 financial metrics from the provided documents using Claude.
    Financial documents (not loan agreement / ESG reports) are prioritised.
    """
    # Combine all document text, labelled by filename
    combined_text_parts = []
    for doc in documents:
        if doc.get("full_text"):
            combined_text_parts.append(
                f"=== DOCUMENT: {doc['filename']} ===\n{doc['full_text']}"
            )

    combined_text = "\n\n".join(combined_text_parts)

    # Truncate to avoid exceeding context limits (~180k chars)
    if len(combined_text) > 180_000:
        combined_text = combined_text[:180_000] + "\n[...truncated for length...]"

    metric_def_text = "\n".join(
        f"- {name}: {defn}" for name, defn in METRIC_DEFINITIONS.items()
    )

    system = EXTRACTION_SYSTEM_PROMPT.format(metric_definitions=metric_def_text)

    client = get_client()
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        system=system,
        messages=[
            {
                "role": "user",
                "content": (
                    "Extract all financial metrics from the following documents:\n\n"
                    + combined_text
                ),
            }
        ],
    )

    raw = response.content[0].text.strip()
    # Strip any accidental markdown fences
    raw = re.sub(r"^```[a-z]*\n?", "", raw)
    raw = re.sub(r"\n?```$", "", raw)

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"years": [], "metrics": {}, "parse_error": raw[:500]}
