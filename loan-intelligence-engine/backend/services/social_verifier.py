"""
Social loan verification module.
Extracts social outcome claims, cross-references financial allocations,
and checks each claim for a binding loan covenant.
"""
import os
import json
import re
from typing import List, Dict, Any

import anthropic
from models.report_schema import SocialClaim, SocialVerificationResult

_client = None


def get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    return _client


SOCIAL_SYSTEM = """You are a social impact and lending specialist at NatWest.
Analyse the provided supporting document and loan agreement for a Social Loan.

For each social outcome claim or KPI found:
1. State the claim verbatim with page citation
2. Check whether a specific financial allocation supports it (cross-ref with the financial data provided)
3. Check whether there is a binding loan covenant that enforces this claim
4. Give a verdict: VERIFIED (has financial allocation and binding covenant),
   PARTIALLY_VERIFIED (has one but not the other), or UNVERIFIED (neither)

Return ONLY valid JSON. No prose, no markdown fences.
Schema:
{{
  "claims": [
    {{
      "claim_text": "<verbatim claim>",
      "document_filename": "<string>",
      "page_number": <int or null>,
      "social_objective": "<e.g. Affordable Housing, Employment, Healthcare Access>",
      "financial_allocation_found": true | false,
      "financial_allocation_amount": <number or null>,
      "financial_allocation_currency": "<string or null>",
      "has_binding_covenant": true | false,
      "covenant_clause": "<string or null>",
      "verdict": "VERIFIED" | "PARTIALLY_VERIFIED" | "UNVERIFIED",
      "verdict_reasoning": "<one sentence>"
    }}
  ],
  "overall_assessment": "<one paragraph summary>"
}}
"""


async def verify_social_claims(
    documents: List[Dict[str, Any]],
    financial_data: Dict[str, Any],
) -> SocialVerificationResult:
    social_doc = None
    for doc in documents:
        name_lower = doc["filename"].lower()
        if any(k in name_lower for k in ["social", "impact", "community", "csr"]):
            social_doc = doc
            break
    if social_doc is None and documents:
        non_loan = [
            d for d in documents
            if not any(k in d["filename"].lower() for k in ["loan", "agreement", "facility"])
        ]
        if non_loan:
            social_doc = max(non_loan, key=lambda d: len(d.get("full_text", "")))

    loan_doc = None
    for doc in documents:
        if any(k in doc["filename"].lower() for k in ["loan", "agreement", "facility"]):
            loan_doc = doc
            break

    combined = ""
    if social_doc:
        combined += f"=== SOCIAL DOCUMENT: {social_doc['filename']} ===\n{social_doc['full_text'][:60_000]}\n\n"
    if loan_doc:
        combined += f"=== LOAN AGREEMENT: {loan_doc['filename']} ===\n{loan_doc['full_text'][:30_000]}\n\n"
    combined += f"FINANCIAL DATA SUMMARY:\n{json.dumps(financial_data.get('metrics', {}), default=str)[:10_000]}"

    client = get_client()
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        system=SOCIAL_SYSTEM,
        messages=[{"role": "user", "content": combined or "No social document found."}],
    )

    raw = response.content[0].text.strip()
    raw = re.sub(r"^```[a-z]*\n?", "", raw)
    raw = re.sub(r"\n?```$", "", raw)

    try:
        data = json.loads(raw)
        claims = [SocialClaim(**c) for c in data.get("claims", [])]
        overall = data.get("overall_assessment", "")
        return SocialVerificationResult(claims=claims, overall_assessment=overall)
    except Exception:
        return SocialVerificationResult(claims=[], overall_assessment="Verification could not be completed.")
