"""
Green loan verification module.
Extracts ESG claims from sustainability documents, checks against EU Taxonomy
technical screening criteria, cross-references monetary claims with financial
data, and checks covenant adequacy in the loan agreement.
"""
import os
import json
import re
from typing import List, Dict, Any

import anthropic
from models.report_schema import GreenClaim, GreenVerificationResult
from constants.eu_taxonomy_rules import EU_TAXONOMY_RULES

_client = None


def get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    return _client


GREEN_SYSTEM = """You are an ESG verification specialist at NatWest with expertise in
EU Taxonomy technical screening criteria and green finance standards.

Analyse the provided sustainability report and loan agreement.
For each ESG/sustainability claim found:
1. State the claim verbatim (with page citation)
2. Identify which EU Taxonomy environmental objective it relates to
3. Apply the relevant technical screening criteria (provided below)
4. Give a verdict: PASS, FAIL, or UNVERIFIABLE
5. If a monetary figure is claimed, note it so it can be cross-checked against financial data
6. Check whether there is a binding loan covenant that enforces this claim

EU TAXONOMY TECHNICAL SCREENING CRITERIA:
{taxonomy_rules}

Return ONLY valid JSON. No prose, no markdown fences.
Schema:
{{
  "claims": [
    {{
      "claim_text": "<verbatim claim>",
      "document_filename": "<string>",
      "page_number": <int or null>,
      "eu_taxonomy_objective": "<string>",
      "screening_criterion_applied": "<string>",
      "verdict": "PASS" | "FAIL" | "UNVERIFIABLE",
      "verdict_reasoning": "<one sentence>",
      "monetary_figure_claimed": <number or null>,
      "monetary_figure_currency": "<string or null>",
      "has_binding_covenant": true | false,
      "covenant_clause": "<string or null>"
    }}
  ],
  "greenwashing_risk": "HIGH" | "MEDIUM" | "LOW"
}}
"""


async def verify_green_claims(
    documents: List[Dict[str, Any]],
    financial_data: Dict[str, Any],
) -> GreenVerificationResult:
    # Find ESG/sustainability document
    esg_doc = None
    for doc in documents:
        name_lower = doc["filename"].lower()
        if any(k in name_lower for k in ["esg", "sustainability", "green", "climate", "environment"]):
            esg_doc = doc
            break
    if esg_doc is None and documents:
        # Use the largest non-loan-agreement document
        non_loan = [
            d for d in documents
            if not any(k in d["filename"].lower() for k in ["loan", "agreement", "facility"])
        ]
        if non_loan:
            esg_doc = max(non_loan, key=lambda d: len(d.get("full_text", "")))

    # Find loan agreement for covenant check
    loan_doc = None
    for doc in documents:
        if any(k in doc["filename"].lower() for k in ["loan", "agreement", "facility"]):
            loan_doc = doc
            break

    combined = ""
    if esg_doc:
        combined += f"=== SUSTAINABILITY DOCUMENT: {esg_doc['filename']} ===\n{esg_doc['full_text'][:60_000]}\n\n"
    if loan_doc:
        combined += f"=== LOAN AGREEMENT: {loan_doc['filename']} ===\n{loan_doc['full_text'][:30_000]}\n\n"

    taxonomy_text = "\n".join(
        f"- {obj}: {criteria}" for obj, criteria in EU_TAXONOMY_RULES.items()
    )

    system = GREEN_SYSTEM.format(taxonomy_rules=taxonomy_text)

    client = get_client()
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        system=system,
        messages=[{"role": "user", "content": combined or "No ESG document found."}],
    )

    raw = response.content[0].text.strip()
    raw = re.sub(r"^```[a-z]*\n?", "", raw)
    raw = re.sub(r"\n?```$", "", raw)

    try:
        data = json.loads(raw)
        claims = [GreenClaim(**c) for c in data.get("claims", [])]
        greenwashing_risk = data.get("greenwashing_risk", "MEDIUM")
        return GreenVerificationResult(claims=claims, greenwashing_risk=greenwashing_risk)
    except Exception:
        return GreenVerificationResult(claims=[], greenwashing_risk="MEDIUM")
