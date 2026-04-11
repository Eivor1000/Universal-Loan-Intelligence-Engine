"""
Social Loan claim verifier using the Anthropic Claude API.

Activated only when loan_type == SOCIAL_LOAN.

Social Loan Principles (SLP) alignment framework used:
  - Use of proceeds must fund eligible social projects (housing, healthcare,
    education, employment generation, food security, socioeconomic advancement)
  - Eligible target populations: people below the poverty line, excluded communities,
    migrants, people with disabilities, vulnerable groups
  - Borrower must maintain a Social Loan Framework (or equivalent)
  - Impact reporting must be committed to (quantitative preferred)

Each claim is assigned a status:
  VERIFIED         – claim aligns with SLP and is supported by evidence in documents
  UNVERIFIABLE     – insufficient data to verify
  FLAGGED          – vague, aspirational, or unquantified social impact claim
  UNENFORCEABLE    – no binding KPI, timeline, or reporting obligation attached
  NON_COMPLIANT    – claim explicitly contradicts SLP eligibility criteria
"""

import json
import logging
import os
import re
from typing import Optional

from groq import Groq
import groq as groq_module

from models.report_schema import GreenClaim, RiskLevel, SpecialistFindings

logger = logging.getLogger(__name__)

_GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
_MAX_TOKENS = 4000

_SYSTEM_PROMPT = (
    "You are a senior credit analyst specialising in Social Finance and the "
    "LMA/APLMA/LSTA Social Loan Principles (SLP). "
    "Your task is to extract and verify every social impact claim in the provided documents "
    "against the SLP framework. "
    "Output strictly valid JSON — no explanatory text outside the JSON."
)

_SOCIAL_LOAN_PRINCIPLES = """\
SOCIAL LOAN PRINCIPLES (SLP) FRAMEWORK:

1. USE OF PROCEEDS — must fund eligible social projects:
   Eligible categories: affordable housing, access to essential services (healthcare,
   education, finance), employment generation, food security and sustainable food systems,
   socioeconomic advancement and empowerment.

2. ELIGIBLE TARGET POPULATIONS:
   People living below the poverty line, excluded and/or marginalised communities,
   people with disabilities, migrants and/or displaced persons, undereducated persons,
   underserved, owing to a lack of quality infrastructure, victims of natural disasters,
   people in remote areas.

3. PROCESS FOR PROJECT EVALUATION:
   Borrower should communicate social objectives, process to determine eligibility,
   any exclusion criteria applied, and alignment with recognised SDGs.

4. MANAGEMENT OF PROCEEDS:
   Net proceeds should be credited to a dedicated sub-account or otherwise tracked.

5. REPORTING:
   Borrower should report annually on social KPIs. Quantitative metrics preferred.
   Confidentiality may limit granularity but intent must be stated.
"""

_USER_TEMPLATE = """\
{slp_framework}

---

DOCUMENT TEXT:
{document_text}

---

TASK:
1. Extract EVERY social impact claim, commitment, or statement in the documents above.
   A social claim includes any reference to community benefit, social outcomes, target
   populations, SDG alignment, social KPIs, impact measurement, beneficiary numbers,
   use-of-proceeds restrictions to social categories, or social reporting commitments.

2. For each claim assign a status:
   - VERIFIED:       Claim aligns with SLP eligibility criteria and supporting evidence exists.
   - UNVERIFIABLE:   Documents do not contain sufficient information to confirm or deny.
   - FLAGGED:        Claim is vague, uses hedging language, or lacks quantification.
   - UNENFORCEABLE:  Aspirational with no binding KPI, reporting requirement, or timeline.
   - NON_COMPLIANT:  Claim explicitly uses proceeds for ineligible purposes or excludes eligible groups.

3. Determine overall social greenwashing risk:
   - HIGH:   Multiple NON_COMPLIANT, FLAGGED, or UNENFORCEABLE claims;
             no quantitative social KPIs; no reporting commitment.
   - MEDIUM: Some claims verified, some aspirational; reporting commitment present but vague.
   - LOW:    Majority of claims VERIFIED with quantitative KPIs and clear reporting obligations.

Return a single JSON object:
{{
  "greenwashing_risk_rating": "<HIGH|MEDIUM|LOW>",
  "claims": [
    {{
      "claim_text": "<exact or close paraphrase of the claim>",
      "claim_type": "<one of: use_of_proceeds | target_population | impact_metric | reporting_commitment | sdg_alignment | other>",
      "metric_mentioned": <numeric value or null>,
      "metric_unit": "<unit or null, e.g. 'households', 'jobs', '%'>",
      "target_year": <integer year or null>,
      "source_page": <integer or null>,
      "source_section": "<document section title or null>",
      "status": "<VERIFIED|UNVERIFIABLE|FLAGGED|UNENFORCEABLE|NON_COMPLIANT>",
      "evidence": "<one sentence explaining the status>",
      "taxonomy_criterion": "<which SLP principle this relates to, or null>"
    }}
  ]
}}

Extract ALL claims found — do not skip aspirational or vague ones.
"""


def _parse_json(raw: str) -> dict:
    cleaned = re.sub(r"^```(?:json)?\s*", "", raw.strip(), flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned.strip())
    return json.loads(cleaned)


def _safe_risk_level(raw: Optional[str]) -> RiskLevel:
    if raw and raw.upper() in RiskLevel.__members__:
        return RiskLevel[raw.upper()]
    return RiskLevel.MEDIUM


def verify_social_claims(
    combined_text: str,
    sector: Optional[str] = None,
) -> SpecialistFindings:
    """
    Extract and verify all social impact claims against the Social Loan Principles.

    Args:
        combined_text: Full text of all uploaded documents.
        sector:        Borrower's industry sector (informational only for social).

    Returns:
        SpecialistFindings with per-claim assessments and overall risk rating.
    """
    api_key = os.environ.get("GROQ_API_KEY", "")
    if not api_key:
        raise EnvironmentError("GROQ_API_KEY is not set.")

    client = Groq(api_key=api_key)

    user_prompt = _USER_TEMPLATE.format(
        slp_framework=_SOCIAL_LOAN_PRINCIPLES,
        document_text=combined_text[:90_000],
    )

    logger.info("Calling Groq %s for social claim verification", _GROQ_MODEL)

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
        logger.error("Groq API error in social_verifier: %s", exc)
        return SpecialistFindings(greenwashing_risk_rating=RiskLevel.HIGH)

    try:
        payload = _parse_json(raw)
    except (json.JSONDecodeError, ValueError) as exc:
        logger.error("JSON parse error in social_verifier: %s", exc)
        return SpecialistFindings(greenwashing_risk_rating=RiskLevel.HIGH)

    risk_rating = _safe_risk_level(payload.get("greenwashing_risk_rating"))
    raw_claims = payload.get("claims", [])

    valid_statuses = {"VERIFIED", "UNVERIFIABLE", "FLAGGED", "UNENFORCEABLE", "NON_COMPLIANT"}
    # Map NON_COMPLIANT to FAILS_TAXONOMY in the model's count fields for consistency
    status_counts: dict[str, int] = {
        "VERIFIED": 0, "UNVERIFIABLE": 0, "FAILS_TAXONOMY": 0,
        "FLAGGED": 0, "UNENFORCEABLE": 0,
    }

    claims: list[GreenClaim] = []
    for idx, c in enumerate(raw_claims):
        if not isinstance(c, dict):
            continue
        status = str(c.get("status", "UNVERIFIABLE")).upper()
        if status not in valid_statuses:
            status = "UNVERIFIABLE"

        # Map NON_COMPLIANT → FAILS_TAXONOMY for SpecialistFindings counter
        count_key = "FAILS_TAXONOMY" if status == "NON_COMPLIANT" else status
        status_counts[count_key] = status_counts.get(count_key, 0) + 1

        metric = c.get("metric_mentioned")
        try:
            metric = float(metric) if metric is not None else None
        except (TypeError, ValueError):
            metric = None

        claims.append(GreenClaim(
            claim_id=f"sc-{idx+1:03d}",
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
        "Social verification complete: %d claims, risk=%s",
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
