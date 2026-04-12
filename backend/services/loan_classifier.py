"""
Loan type classifier using the Anthropic Claude API.

Reads the loan agreement text and classifies the facility into one of seven
loan types.  Alongside the classification the module also extracts:
  - Loan amount and currency
  - Borrower name
  - Key financial covenants mentioned in the agreement
  - The specific clause(s) that support the classification
  - The list of specialist analysis modules that should be activated for this
    loan type (e.g. green_verifier for GREEN_LOAN)

MODULE ACTIVATION MAP
─────────────────────
GENERAL_CORPORATE  → [ratio_analysis, benchmark_comparison]
GREEN_LOAN         → [ratio_analysis, benchmark_comparison, green_verifier, contradiction_detector]
SOCIAL_LOAN        → [ratio_analysis, benchmark_comparison, social_verifier, contradiction_detector]
REAL_ESTATE        → [ratio_analysis, benchmark_comparison]
TRADE_FINANCE      → [ratio_analysis]
SME                → [ratio_analysis, benchmark_comparison]
INFRASTRUCTURE     → [ratio_analysis, benchmark_comparison]
"""

import json
import logging
import os
import re
from typing import Optional

from groq import Groq
import groq as groq_module

from models.loan_schema import ConfidenceLevel, LoanClassification, LoanType

logger = logging.getLogger(__name__)

_GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
_MAX_TOKENS_CLASSIFICATION = 2000

# ---------------------------------------------------------------------------
# Module activation rules per loan type
# ---------------------------------------------------------------------------

_MODULE_MAP: dict[str, list[str]] = {
    LoanType.GENERAL_CORPORATE:  ["ratio_analysis", "benchmark_comparison"],
    LoanType.GREEN_LOAN:         ["ratio_analysis", "benchmark_comparison", "green_verifier", "contradiction_detector"],
    LoanType.SOCIAL_LOAN:        ["ratio_analysis", "benchmark_comparison", "social_verifier", "contradiction_detector"],
    LoanType.REAL_ESTATE:        ["ratio_analysis", "benchmark_comparison"],
    LoanType.TRADE_FINANCE:      ["ratio_analysis"],
    LoanType.SME:                ["ratio_analysis", "benchmark_comparison"],
    LoanType.INFRASTRUCTURE:     ["ratio_analysis", "benchmark_comparison"],
}

# ---------------------------------------------------------------------------
# Prompt templates
# ---------------------------------------------------------------------------

_SYSTEM_PROMPT = (
    "You are a senior credit structuring specialist at a commercial bank. "
    "You will be given the full text of a loan agreement or term sheet. "
    "Your task is to classify the loan facility type and extract key structured "
    "information. Output only valid JSON — no explanatory text outside the JSON."
)

_USER_TEMPLATE = """\
LOAN AGREEMENT TEXT:
{loan_text}

---

CLASSIFICATION TASK:
Read the document above and return a JSON object with exactly these fields:

{{
  "loan_type": "<one of: GENERAL_CORPORATE | GREEN_LOAN | SOCIAL_LOAN | REAL_ESTATE | TRADE_FINANCE | SME | INFRASTRUCTURE>",
  "confidence": "<one of: HIGH | MEDIUM | LOW>",
  "basis": "<1–3 sentence explanation of why this loan type was chosen>",
  "clause_reference": "<the specific clause number or section title that best supports the classification, or null>",
  "loan_amount": <numeric loan amount as a float, or null>,
  "loan_currency": "<ISO currency code, e.g. GBP, USD, EUR, or null>",
  "borrower_name": "<full legal name of the borrower entity, or null>",
  "covenants_detected": [
    "<each financial covenant mentioned verbatim, e.g. 'Net Debt/EBITDA < 3.5x', or the closest paraphrase>",
    "..."
  ]
}}

LOAN TYPE DEFINITIONS:
- GENERAL_CORPORATE: Standard revolving credit facility or term loan with no specific use-of-proceeds restrictions.
- GREEN_LOAN: Loan explicitly linked to Green Loan Principles, EU Taxonomy, or use of proceeds restricted to environmental/climate projects.
- SOCIAL_LOAN: Loan linked to Social Loan Principles or use of proceeds restricted to social-impact projects.
- REAL_ESTATE: Mortgage, property development loan, or commercial real estate finance.
- TRADE_FINANCE: Letter of credit, invoice discounting, supply-chain finance, or import/export loan.
- SME: Loan explicitly to a small or medium-sized enterprise (typically annual turnover < £50m or as regulatorily defined).
- INFRASTRUCTURE: Project finance or long-tenor loan for infrastructure assets (energy, transport, utilities, telecoms).

Confidence levels:
- HIGH:   Clear explicit statements support the classification without ambiguity.
- MEDIUM: Classification is likely but some ambiguity exists.
- LOW:    Document is incomplete or contradictory; classification is uncertain.

Use null for any field that cannot be determined from the provided text.
Do not add any keys beyond those specified above.
"""


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _build_user_prompt(loan_text: str) -> str:
    """Assemble the user-turn prompt, trimming text to context window limits."""
    snippet = loan_text[:22_000]  # trimmed to fit Groq free tier 12k TPM limit
    return _USER_TEMPLATE.format(loan_text=snippet)


def _parse_json_response(raw: str) -> dict:
    """Strip markdown fences and parse JSON from the model response."""
    cleaned = re.sub(r"^```(?:json)?\s*", "", raw.strip(), flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned.strip())
    return json.loads(cleaned)


def _safe_loan_type(raw: Optional[str]) -> LoanType:
    """Map raw string to LoanType enum, falling back to GENERAL_CORPORATE."""
    if raw and raw.upper() in LoanType.__members__:
        return LoanType[raw.upper()]
    logger.warning("Unrecognised loan_type '%s' — defaulting to GENERAL_CORPORATE", raw)
    return LoanType.GENERAL_CORPORATE


def _safe_confidence(raw: Optional[str]) -> ConfidenceLevel:
    """Map raw string to ConfidenceLevel, falling back to LOW."""
    if raw and raw.upper() in ConfidenceLevel.__members__:
        return ConfidenceLevel[raw.upper()]
    return ConfidenceLevel.LOW


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def classify_loan(loan_text: str) -> LoanClassification:
    """
    Classify the loan facility type and extract key structured information.

    Args:
        loan_text: Full text of the loan agreement or term sheet.

    Returns:
        LoanClassification — validated Pydantic model.
        On API error, returns a LOW-confidence GENERAL_CORPORATE classification
        with the error recorded in `classification_error`.
    """
    api_key = os.environ.get("GROQ_API_KEY", "")
    if not api_key:
        raise EnvironmentError("GROQ_API_KEY is not set.")

    client = Groq(api_key=api_key)
    user_prompt = _build_user_prompt(loan_text)

    logger.info(
        "Calling Groq %s for loan classification (%d chars input)",
        _GROQ_MODEL,
        len(user_prompt),
    )

    raw_response = ""
    import time
    for attempt in range(3):
        try:
            response = client.chat.completions.create(
                model=_GROQ_MODEL,
                max_tokens=_MAX_TOKENS_CLASSIFICATION,
                messages=[
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
            )
            raw_response = response.choices[0].message.content
            logger.debug("Raw classification response: %s", raw_response[:400])
            break
        except groq_module.RateLimitError as exc:
            wait = 5 * (attempt + 1)
            logger.warning("Rate limit in loan_classifier (attempt %d/3), retrying in %ds", attempt + 1, wait)
            time.sleep(wait)
        except groq_module.APIError as exc:
            logger.error("Groq API error during loan classification: %s", exc)
            return LoanClassification(
                loan_type=LoanType.GENERAL_CORPORATE,
                confidence=ConfidenceLevel.LOW,
                basis="Classification failed — API error.",
                modules_to_activate=_MODULE_MAP[LoanType.GENERAL_CORPORATE],
                classification_error=str(exc),
            )
    else:
        return LoanClassification(
            loan_type=LoanType.GENERAL_CORPORATE,
            confidence=ConfidenceLevel.LOW,
            basis="Classification failed — rate limit after retries.",
            modules_to_activate=_MODULE_MAP[LoanType.GENERAL_CORPORATE],
            classification_error="Rate limit exceeded after 3 retries",
        )

    # --- Parse and validate JSON response ---
    try:
        payload = _parse_json_response(raw_response)
    except (json.JSONDecodeError, ValueError) as exc:
        logger.error("Failed to parse classification JSON: %s", exc)
        return LoanClassification(
            loan_type=LoanType.GENERAL_CORPORATE,
            confidence=ConfidenceLevel.LOW,
            basis="Classification failed — JSON parse error.",
            modules_to_activate=_MODULE_MAP[LoanType.GENERAL_CORPORATE],
            classification_error=f"JSON parse error: {exc}",
        )

    loan_type = _safe_loan_type(payload.get("loan_type"))
    confidence = _safe_confidence(payload.get("confidence"))

    covenants = payload.get("covenants_detected", [])
    if not isinstance(covenants, list):
        covenants = []

    loan_amount = payload.get("loan_amount")
    if loan_amount is not None:
        try:
            loan_amount = float(loan_amount)
        except (ValueError, TypeError):
            loan_amount = None

    logger.info(
        "Loan classification complete: %s (confidence=%s)",
        loan_type.value,
        confidence.value,
    )

    return LoanClassification(
        loan_type=loan_type,
        confidence=confidence,
        basis=str(payload.get("basis", "")),
        clause_reference=payload.get("clause_reference"),
        modules_to_activate=_MODULE_MAP.get(loan_type, []),
        loan_amount=loan_amount,
        loan_currency=payload.get("loan_currency"),
        borrower_name=payload.get("borrower_name"),
        covenants_detected=[str(c) for c in covenants],
    )
