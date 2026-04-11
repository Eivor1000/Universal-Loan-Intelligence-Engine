"""
LLM-based credit memo generation.
Produces a 9-section professional report with every number cited.
Overall risk rating is computed arithmetically before report generation.
"""
import os
import json
import re
from typing import List, Dict, Any

import anthropic
from models.financial_schema import RatioResult
from models.loan_schema import LoanClassification
from models.report_schema import CreditMemo

_client = None


def get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    return _client


def _compute_overall_risk(
    ratios: List[RatioResult],
    specialist_findings: Dict[str, Any],
) -> str:
    red_flags = sum(1 for r in ratios if r.risk_flag == "RED_FLAG")
    if red_flags >= 2:
        risk = "HIGH"
    elif red_flags == 1:
        risk = "MEDIUM"
    else:
        risk = "LOW"

    greenwashing = specialist_findings.get("greenwashing_risk")
    if greenwashing == "HIGH":
        if risk == "LOW":
            risk = "MEDIUM"
        elif risk == "MEDIUM":
            risk = "HIGH"

    return risk


MEMO_SYSTEM = """You are a senior credit analyst at NatWest writing a formal credit memorandum.
Write a professional credit memo with EXACTLY 9 numbered sections:

1. Executive Summary
2. Borrower Overview
3. Financial Performance
4. Leverage Analysis
5. Liquidity Analysis
6. Debt Service Capacity
7. Specialist Findings (ESG/Green/Social — write "Not Applicable" if loan type is General Corporate)
8. Key Risks
9. Recommendation

REQUIREMENTS:
- Every financial figure MUST be cited: (Source: <document_filename>, Page <number>, <section>)
- Every ratio MUST include its value, trend, and benchmark comparison
- The recommendation must state the overall risk rating and justify it with specific cited evidence
- Write in formal NatWest credit analysis style
- Return the memo as a single JSON object with section titles as keys and section text as values
- No markdown fences in response

Schema:
{{
  "overall_risk_rating": "HIGH" | "MEDIUM" | "LOW",
  "sections": {{
    "1_executive_summary": "<text>",
    "2_borrower_overview": "<text>",
    "3_financial_performance": "<text>",
    "4_leverage_analysis": "<text>",
    "5_liquidity_analysis": "<text>",
    "6_debt_service_capacity": "<text>",
    "7_specialist_findings": "<text>",
    "8_key_risks": "<text>",
    "9_recommendation": "<text>"
  }}
}}
"""


async def generate_credit_memo(
    financial_data: Dict[str, Any],
    ratios: List[RatioResult],
    loan_classification: LoanClassification,
    specialist_findings: Dict[str, Any],
    documents: List[Dict[str, Any]],
) -> CreditMemo:
    overall_risk = _compute_overall_risk(ratios, specialist_findings)

    ratios_summary = json.dumps([r.dict() for r in ratios], default=str)
    financial_summary = json.dumps(financial_data, default=str)
    specialist_summary = json.dumps(specialist_findings, default=str)

    prompt = f"""
LOAN CLASSIFICATION:
{loan_classification.dict()}

OVERALL RISK RATING (computed arithmetically): {overall_risk}

FINANCIAL DATA:
{financial_summary[:30_000]}

RATIO ANALYSIS:
{ratios_summary[:20_000]}

SPECIALIST FINDINGS:
{specialist_summary[:10_000]}

DOCUMENT FILENAMES AVAILABLE FOR CITATION:
{[d['filename'] for d in documents]}

Write the credit memorandum now.
"""

    client = get_client()
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=8192,
        system=MEMO_SYSTEM,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = response.content[0].text.strip()
    raw = re.sub(r"^```[a-z]*\n?", "", raw)
    raw = re.sub(r"\n?```$", "", raw)

    try:
        data = json.loads(raw)
        return CreditMemo(
            overall_risk_rating=data.get("overall_risk_rating", overall_risk),
            sections=data.get("sections", {}),
        )
    except Exception:
        return CreditMemo(
            overall_risk_rating=overall_risk,
            sections={"1_executive_summary": raw[:2000]},
        )
