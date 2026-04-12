"""
Green Loan / ESG claim verifier using the Anthropic Claude API.

Activated only when loan_type == GREEN_LOAN.

Steps:
1.  Extract every environmental/sustainability claim from the combined document text.
2.  For each claim, assess it against the applicable EU Taxonomy technical screening
    criteria for the borrower's sector.
3.  Assign a status to each claim:
      VERIFIED        – claim meets the relevant EU Taxonomy threshold
      FAILS_TAXONOMY  – claim explicitly fails a screening criterion
      UNVERIFIABLE    – insufficient data in documents to verify
      FLAGGED         – claim is vague, aspirational, or lacks commitment
      UNENFORCEABLE   – claim is aspirational with no binding KPI or target date
4.  Compute an overall greenwashing risk rating (LOW / MEDIUM / HIGH).
5.  Return a SpecialistFindings model.
"""

import json
import logging
import os
import re
import uuid
from typing import Optional

from groq import Groq
import groq as groq_module

from constants.eu_taxonomy_rules import get_criteria_for_sector
from models.report_schema import GreenClaim, RiskLevel, SpecialistFindings

logger = logging.getLogger(__name__)

_GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
_MAX_TOKENS = 2000

# ---------------------------------------------------------------------------
# Prompt
# ---------------------------------------------------------------------------

_SYSTEM_PROMPT = (
    "You are a senior ESG analyst and EU Taxonomy specialist at a commercial bank. "
    "Your task is to extract and independently verify every environmental sustainability "
    "claim found in the provided loan and financial documents. "
    "You must apply the EU Taxonomy technical screening criteria provided. "
    "Output strictly valid JSON — no explanatory text outside the JSON."
)

_USER_TEMPLATE = """\
APPLICABLE EU TAXONOMY CRITERIA FOR SECTOR "{sector}":
{criteria_text}

---

DOCUMENT TEXT:
{document_text}

---

TASK:
1. Extract EVERY environmental or sustainability claim made in the documents above.
   A claim is any statement about environmental goals, ESG targets, carbon emissions,
   renewable energy usage, green certifications, sustainability frameworks,
   climate pledges, or environmental impact.

2. For each claim, assess it against the EU Taxonomy criteria above and assign a status:
   - VERIFIED:        The claim meets the relevant EU Taxonomy technical threshold with evidence present.
   - FAILS_TAXONOMY:  The claim explicitly does NOT meet a Taxonomy threshold (state the gap).
   - UNVERIFIABLE:    The documents do not contain sufficient data to verify or refute the claim.
   - FLAGGED:         The claim is vague, uses hedging language ("aims to", "works towards"),
                      lacks a specific metric, or cannot be independently audited.
   - UNENFORCEABLE:   The claim is aspirational with no binding KPI, timeline, or penalty clause.

3. Determine an overall greenwashing risk rating:
   - HIGH:   Multiple FLAGGED/FAILS_TAXONOMY/UNENFORCEABLE claims, especially in use-of-proceeds clauses.
   - MEDIUM: Some unverifiable or aspirational claims but core use-of-proceeds is solid.
   - LOW:    Majority of claims are VERIFIED with robust evidence.

Return a single JSON object:
{{
  "greenwashing_risk_rating": "<HIGH|MEDIUM|LOW>",
  "claims": [
    {{
      "claim_text": "<exact or close paraphrase of the claim>",
      "claim_type": "<one of: emissions_reduction | renewable_energy | energy_efficiency | biodiversity | circular_economy | social_impact | general_esg | other>",
      "metric_mentioned": <numeric value or null>,
      "metric_unit": "<unit string or null, e.g. '%', 'tCO2e', 'kWh'>",
      "target_year": <integer year or null>,
      "source_page": <integer page number or null>,
      "source_section": "<document section title or null>",
      "status": "<VERIFIED|FAILS_TAXONOMY|UNVERIFIABLE|FLAGGED|UNENFORCEABLE>",
      "evidence": "<one sentence explaining why this status was assigned>",
      "taxonomy_criterion": "<criterion name from the rules above, or null>"
    }}
  ]
}}

Extract ALL claims you find — do not skip aspirational or vague ones.
Use null for any field that cannot be determined.
"""


def _build_criteria_text(sector: Optional[str]) -> str:
    criteria_list = get_criteria_for_sector(sector or "")
    if not criteria_list:
        return "No sector-specific EU Taxonomy criteria found. Apply general sustainability best practices."
    parts = []
    for c in criteria_list:
        lines = [
            f"Activity: {c['activity']}",
            f"Objective: {c['objective']}",
            f"Substantial Contribution: {c['substantial_contribution_criteria']}",
            "Do No Significant Harm (DNSH): " + " | ".join(c.get("dnsh_criteria", [])),
        ]
        parts.append("\n".join(lines))
    return "\n\n".join(parts)


def _parse_json(raw: str) -> dict:
    cleaned = re.sub(r"^```(?:json)?\s*", "", raw.strip(), flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned.strip())
    return json.loads(cleaned)


def _safe_risk_level(raw: Optional[str]) -> RiskLevel:
    if raw and raw.upper() in RiskLevel.__members__:
        return RiskLevel[raw.upper()]
    return RiskLevel.MEDIUM


def verify_green_claims(
    combined_text: str,
    sector: Optional[str] = None,
) -> SpecialistFindings:
    """
    Extract and verify all ESG/green sustainability claims in the document text.

    Args:
        combined_text: Full text of all uploaded documents combined.
        sector:        Borrower's industry sector (used to select Taxonomy criteria).

    Returns:
        SpecialistFindings with per-claim assessments and an overall risk rating.
    """
    api_key = os.environ.get("GROQ_API_KEY", "")
    if not api_key:
        raise EnvironmentError("GROQ_API_KEY is not set.")

    client = Groq(api_key=api_key)
    criteria_text = _build_criteria_text(sector)

    user_prompt = _USER_TEMPLATE.format(
        sector=sector or "Unknown",
        criteria_text=criteria_text,
        document_text=combined_text[:18_000],
    )

    logger.info("Calling Groq %s for green claim verification", _GROQ_MODEL)

    import time
    raw = ""
    for attempt in range(3):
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
            break
        except groq_module.RateLimitError as exc:
            wait = 5 * (attempt + 1)
            logger.warning("Rate limit in green_verifier (attempt %d/3), retrying in %ds", attempt + 1, wait)
            time.sleep(wait)
        except groq_module.APIError as exc:
            logger.error("Groq API error in green_verifier: %s", exc)
            return SpecialistFindings(greenwashing_risk_rating=RiskLevel.HIGH)
    else:
        return SpecialistFindings(greenwashing_risk_rating=RiskLevel.HIGH)

    try:
        payload = _parse_json(raw)
    except (json.JSONDecodeError, ValueError) as exc:
        logger.error("JSON parse error in green_verifier: %s", exc)
        return SpecialistFindings(greenwashing_risk_rating=RiskLevel.HIGH)

    risk_rating = _safe_risk_level(payload.get("greenwashing_risk_rating"))
    raw_claims = payload.get("claims", [])

    claims: list[GreenClaim] = []
    status_counts: dict[str, int] = {
        "VERIFIED": 0, "UNVERIFIABLE": 0, "FAILS_TAXONOMY": 0,
        "FLAGGED": 0, "UNENFORCEABLE": 0,
    }

    for idx, c in enumerate(raw_claims):
        if not isinstance(c, dict):
            continue
        status = str(c.get("status", "UNVERIFIABLE")).upper()
        if status not in status_counts:
            status = "UNVERIFIABLE"
        status_counts[status] += 1

        metric = c.get("metric_mentioned")
        try:
            metric = float(metric) if metric is not None else None
        except (TypeError, ValueError):
            metric = None

        claims.append(GreenClaim(
            claim_id=f"gc-{idx+1:03d}",
            claim_text=str(c.get("claim_text", "")),
            claim_type=c.get("claim_type"),
            metric_mentioned=metric,
            metric_unit=c.get("metric_unit"),
            target_year=c.get("target_year"),
            source_page=c.get("source_page"),
            source_section=c.get("source_section"),
            status=status,
            evidence=c.get("evidence"),
            taxonomy_criterion=c.get("taxonomy_criterion"),
        ))

    logger.info(
        "Green verification complete: %d claims, risk=%s",
        len(claims), risk_rating.value,
    )

    return SpecialistFindings(
        greenwashing_risk_rating=risk_rating,
        total_claims=len(claims),
        verified=status_counts["VERIFIED"],
        unverifiable=status_counts["UNVERIFIABLE"],
        fails_taxonomy=status_counts["FAILS_TAXONOMY"],
        flagged=status_counts["FLAGGED"],
        unenforceable=status_counts["UNENFORCEABLE"],
        claims_detail=claims,
    )
