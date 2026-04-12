"""
Contradiction detector — cross-references ESG/social claims against financial data.

Uses the Anthropic Claude API to identify statements in the company's sustainability
or social disclosures that are materially inconsistent with what the financial
statements actually show.

Examples of contradictions detected:
  - "Our revenues declined 15% year-on-year" in financials vs
    "We delivered strong growth" in sustainability report
  - Claiming 100% renewable energy while capex shows zero energy transition spend
  - Claiming to support SME supply chains while creditor days increased 40% (squeezing suppliers)
  - Green loan proceeds earmarked for 'sustainability' while EBITDA margin declining 3 years

Each contradiction is given a severity:
  MATERIAL  — directly undermines the loan classification or use-of-proceeds claims
  MODERATE  — relevant and worth disclosing in the credit memo but not a deal-breaker alone
  MINOR     — incidental inconsistency with limited credit relevance
"""

import json
import logging
import os
import re
from typing import Optional

from groq import Groq
import groq as groq_module

from models.report_schema import Contradiction, RatioResult, SpecialistFindings

logger = logging.getLogger(__name__)

_GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
_MAX_TOKENS = 2000

_SYSTEM_PROMPT = (
    "You are a forensic credit analyst trained to detect inconsistencies between "
    "a company's public sustainability/social claims and what its financial data reveals. "
    "You identify material contradictions that a credit committee needs to know. "
    "Output strictly valid JSON — no explanatory text outside the JSON."
)

_USER_TEMPLATE = """\
FINANCIAL RATIO SUMMARY:
{ratio_summary}

---

ESG/SOCIAL CLAIMS (already extracted from documents):
{claims_summary}

---

ADDITIONAL DOCUMENT TEXT (for context):
{document_excerpt}

---

TASK:
Identify every material contradiction between the ESG/social claims listed above
and the financial data in the ratio summary or document text.

A contradiction is where:
- A claim asserts a positive outcome that the financial data contradicts
- A claim about investment or spend is absent from capex or cash flow data
- A claim about growth conflicts with revenue or margin trends
- A claim about supplier/community support conflicts with working capital trends
- A claim about environmental progress has no corresponding financial commitment

For each contradiction found, assign a severity:
- MATERIAL:  Directly undermines the loan classification, use-of-proceeds, or covenant.
             The credit committee must address this before approval.
- MODERATE:  Relevant and requires disclosure in the credit memo.
- MINOR:     Incidental inconsistency; low credit relevance.

Return a single JSON object:
{{
  "contradictions": [
    {{
      "claim_text": "<the ESG/social claim being contradicted>",
      "claim_source": "<where the claim appears, e.g. 'Annual Report 2023, p.12'>",
      "contradicting_data": "<the specific financial data point or trend that contradicts it>",
      "contradicting_source": "<where the financial data comes from, e.g. 'ratio: EBITDA Margin 3yr decline'>",
      "severity": "<MATERIAL|MODERATE|MINOR>"
    }}
  ]
}}

Return an empty contradictions array if no contradictions are found.
Only include genuine contradictions — do not flag claims that simply cannot be verified.
"""


def _build_ratio_summary(ratios: list[RatioResult]) -> str:
    if not ratios:
        return "No ratio data available."
    lines = []
    for r in ratios:
        years_str = ", ".join(
            f"{yr}: {v:.2f}" for yr, v in sorted(r.values.items()) if v is not None
        )
        lines.append(
            f"{r.ratio_name}: [{years_str}] | Trend: {r.trend.value} | Flag: {r.risk_flag.value}"
        )
    return "\n".join(lines)


def _build_claims_summary(findings: Optional[SpecialistFindings]) -> str:
    if not findings or not findings.claims_detail:
        return "No ESG/social claims extracted."
    lines = []
    for c in findings.claims_detail:
        src = f"p.{c.source_page}" if c.source_page else "unknown page"
        lines.append(f'[{c.status}] "{c.claim_text}" ({src})')
    return "\n".join(lines)


def _parse_json(raw: str) -> dict:
    cleaned = re.sub(r"^```(?:json)?\s*", "", raw.strip(), flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned.strip())
    return json.loads(cleaned)


def detect_contradictions(
    combined_text: str,
    ratios: list[RatioResult],
    specialist_findings: Optional[SpecialistFindings],
) -> list[Contradiction]:
    """
    Cross-reference ESG/social claims against financial data to detect contradictions.

    Args:
        combined_text:        Full text of all uploaded documents.
        ratios:               Computed ratio results from the ratio engine.
        specialist_findings:  Green or social verifier output (may be None).

    Returns:
        List of Contradiction objects, ordered by severity (MATERIAL first).
    """
    api_key = os.environ.get("GROQ_API_KEY", "")
    if not api_key:
        raise EnvironmentError("GROQ_API_KEY is not set.")

    client = Groq(api_key=api_key)

    user_prompt = _USER_TEMPLATE.format(
        ratio_summary=_build_ratio_summary(ratios),
        claims_summary=_build_claims_summary(specialist_findings),
        document_excerpt=combined_text[:10_000],
    )

    logger.info("Calling Groq %s for contradiction detection", _GROQ_MODEL)

    try:
        response = client.chat.completions.create(
            model=_GROQ_MODEL,
            max_tokens=_MAX_TOKENS,
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        )
        raw = response.choices[0].message.content
    except groq_module.APIError as exc:
        logger.error("Groq API error in contradiction_detector: %s", exc)
        return []

    try:
        payload = _parse_json(raw)
    except (json.JSONDecodeError, ValueError) as exc:
        logger.error("JSON parse error in contradiction_detector: %s", exc)
        return []

    raw_contradictions = payload.get("contradictions", [])
    contradictions: list[Contradiction] = []

    severity_order = {"MATERIAL": 0, "MODERATE": 1, "MINOR": 2}

    for item in raw_contradictions:
        if not isinstance(item, dict):
            continue
        severity = str(item.get("severity", "MINOR")).upper()
        if severity not in severity_order:
            severity = "MINOR"
        contradictions.append(Contradiction(
            claim_text=str(item.get("claim_text", "")),
            claim_source=str(item.get("claim_source", "")),
            contradicting_data=str(item.get("contradicting_data", "")),
            contradicting_source=str(item.get("contradicting_source", "")),
            severity=severity,
        ))

    # Sort: MATERIAL first, then MODERATE, then MINOR
    contradictions.sort(key=lambda c: severity_order.get(c.severity, 99))

    logger.info(
        "Contradiction detection complete: %d found (%d MATERIAL)",
        len(contradictions),
        sum(1 for c in contradictions if c.severity == "MATERIAL"),
    )
    return contradictions
