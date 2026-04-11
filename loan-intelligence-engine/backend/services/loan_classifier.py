"""
LLM-based loan type classification.
Reads the loan agreement and classifies into one of 7 loan types,
with the exact clause reference cited.
"""
import os
import json
import re
from typing import List, Dict, Any

import anthropic
from models.loan_schema import LoanClassification

_client = None


def get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    return _client


LOAN_TYPES = [
    "General Corporate",
    "Green Loan",
    "Social Loan",
    "Real Estate",
    "Trade Finance",
    "SME",
    "Infrastructure",
]

CLASSIFICATION_SYSTEM = """You are a legal and financial specialist at NatWest.
Read the loan agreement text provided and classify it into EXACTLY ONE of the following loan types:
- General Corporate
- Green Loan
- Social Loan
- Real Estate
- Trade Finance
- SME
- Infrastructure

Also identify:
- The borrower name
- The loan amount and currency
- The governing sector (e.g. Manufacturing, Technology, Real Estate, etc.)
- The specific clause or section that justifies the loan type classification

Return ONLY valid JSON with this exact schema, no prose, no markdown fences:
{
  "loan_type": "<one of the 7 types>",
  "borrower_name": "<string>",
  "loan_amount": <number or null>,
  "loan_currency": "<string or null>",
  "sector": "<sector name>",
  "classification_clause": "<clause/section reference>",
  "classification_reasoning": "<one sentence>"
}
"""


async def classify_loan(documents: List[Dict[str, Any]]) -> LoanClassification:
    """
    Identify the loan agreement document (by heuristic filename match or
    largest doc that mentions 'loan agreement'), then classify it.
    """
    loan_doc = None
    for doc in documents:
        name_lower = doc["filename"].lower()
        if "loan" in name_lower or "agreement" in name_lower or "facility" in name_lower:
            loan_doc = doc
            break

    # Fallback: use the document with most text
    if loan_doc is None and documents:
        loan_doc = max(documents, key=lambda d: len(d.get("full_text", "")))

    if loan_doc is None:
        return LoanClassification(
            loan_type="General Corporate",
            borrower_name="Unknown",
            loan_amount=None,
            loan_currency=None,
            sector="General",
            classification_clause="N/A — no loan agreement found",
            classification_reasoning="No loan agreement document was identified.",
        )

    text = loan_doc["full_text"]
    if len(text) > 80_000:
        text = text[:80_000] + "\n[...truncated...]"

    client = get_client()
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1024,
        system=CLASSIFICATION_SYSTEM,
        messages=[{"role": "user", "content": f"Loan Agreement Document:\n\n{text}"}],
    )

    raw = response.content[0].text.strip()
    raw = re.sub(r"^```[a-z]*\n?", "", raw)
    raw = re.sub(r"\n?```$", "", raw)

    try:
        data = json.loads(raw)
        return LoanClassification(**data)
    except Exception:
        return LoanClassification(
            loan_type="General Corporate",
            borrower_name="Unknown",
            loan_amount=None,
            loan_currency=None,
            sector="General",
            classification_clause="N/A — parse error",
            classification_reasoning=raw[:200],
        )
