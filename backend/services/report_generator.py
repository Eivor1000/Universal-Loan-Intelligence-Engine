"""
Report generator — produces the final structured credit risk memo.

Uses the Anthropic Claude API to write a professional credit memo narrative
from all the structured analysis outputs (ratios, loan classification,
specialist findings, contradictions).

The generator:
1.  Determines overall risk rating (LOW / MEDIUM / HIGH) from the ratio flags
    and specialist findings.
2.  Determines a credit recommendation (APPROVE / CONDITIONAL APPROVAL / DECLINE).
3.  Writes five report sections as structured prose:
      A. Executive Summary
      B. Financial Analysis
      C. Ratio Red Flags & Watchpoints
      D. ESG / Specialist Findings (if applicable)
      E. Recommendation & Conditions
4.  Returns a fully populated RiskReport model.

Risk rating logic (deterministic — not LLM):
  HIGH   — any RED_FLAG ratio, OR greenwashing_risk_rating == HIGH, OR any MATERIAL contradiction
  MEDIUM — any WATCH ratio, OR greenwashing_risk_rating == MEDIUM, OR any MODERATE contradiction
  LOW    — all ratios ACCEPTABLE, no specialist concerns

Recommendation logic (deterministic):
  DECLINE              — overall risk == HIGH AND ≥2 RED_FLAG ratios
  CONDITIONAL APPROVAL — overall risk == HIGH (but < 2 RED_FLAGs) OR overall risk == MEDIUM
  APPROVE              — overall risk == LOW
"""

import logging
import os
import re
from typing import Optional

from groq import Groq
import groq as groq_module

from models.loan_schema import LoanClassification
from models.financial_schema import ExtractedFinancials
from models.report_schema import (
    Contradiction, RatioResult, ReportSection, RiskLevel,
    RiskReport, RiskFlag, SpecialistFindings,
)

logger = logging.getLogger(__name__)

_GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
_MAX_TOKENS_REPORT = 3000

_SYSTEM_PROMPT = (
    "You are a senior credit analyst at NatWest writing a formal credit risk memorandum. "
    "Your writing must be precise, analytical, and suitable for a credit committee. "
    "Use full sentences, professional banking language, and specific financial figures. "
    "Do not use bullet points — write in flowing analytical prose. "
    "Each section should be 150–300 words."
)

_USER_TEMPLATE = """\
BORROWER: {borrower_name}
LOAN TYPE: {loan_type}
LOAN AMOUNT: {loan_amount}
SECTOR: {sector}
OVERALL RISK RATING: {risk_rating}
RECOMMENDATION: {recommendation}

FINANCIAL METRICS (latest year):
{financials_summary}

RATIO RESULTS:
{ratio_summary}

SPECIALIST FINDINGS:
{specialist_summary}

CONTRADICTIONS:
{contradiction_summary}

---

Write a formal credit risk memorandum with exactly these five sections.
Each section heading must appear exactly as shown below (with the letter prefix).

A. EXECUTIVE SUMMARY
[Summarise the borrower profile, loan purpose, key financial strengths and weaknesses
in 2–3 paragraphs. State the overall risk rating and recommendation upfront.]

B. FINANCIAL ANALYSIS
[Analyse the financial performance trend across all available years.
Discuss revenue trajectory, profitability, leverage, and liquidity.
Reference specific figures with year labels.]

C. RATIO RED FLAGS AND WATCHPOINTS
[For each ratio flagged as RED_FLAG or WATCH, explain the concern and its
credit implications. If all ratios are ACCEPTABLE, state that clearly.]

D. ESG AND SPECIALIST FINDINGS
[If green or social loan: discuss the claim verification results, greenwashing
risk rating, and any MATERIAL or MODERATE contradictions found.
If no specialist module was activated, state that this is not applicable
for the loan type and briefly note why.]

E. RECOMMENDATION AND CONDITIONS
[Restate the recommendation. If CONDITIONAL APPROVAL, list specific conditions
precedent (e.g. covenant tightening, additional reporting, independent audits).
If DECLINE, explain the primary rationale. If APPROVE, state any ongoing covenants
or monitoring requirements.]
"""


# ---------------------------------------------------------------------------
# Deterministic risk and recommendation logic
# ---------------------------------------------------------------------------

def _determine_risk_rating(
    ratios: list[RatioResult],
    specialist_findings: Optional[SpecialistFindings],
    contradictions: list[Contradiction],
) -> RiskLevel:
    red_flags = sum(1 for r in ratios if r.risk_flag == RiskFlag.RED_FLAG)
    watches   = sum(1 for r in ratios if r.risk_flag == RiskFlag.WATCH)
    esg_high  = (
        specialist_findings is not None
        and specialist_findings.greenwashing_risk_rating == RiskLevel.HIGH
    )
    mat_contra = sum(1 for c in contradictions if c.severity == "MATERIAL")

    if red_flags > 0 or esg_high or mat_contra > 0:
        return RiskLevel.HIGH
    if watches > 0 or mat_contra == 0 and (
        specialist_findings and specialist_findings.greenwashing_risk_rating == RiskLevel.MEDIUM
    ):
        return RiskLevel.MEDIUM
    return RiskLevel.LOW


def _determine_recommendation(risk_rating: RiskLevel, ratios: list[RatioResult]) -> str:
    red_flag_count = sum(1 for r in ratios if r.risk_flag == RiskFlag.RED_FLAG)
    if risk_rating == RiskLevel.HIGH and red_flag_count >= 2:
        return "DECLINE"
    if risk_rating in (RiskLevel.HIGH, RiskLevel.MEDIUM):
        return "CONDITIONAL APPROVAL"
    return "APPROVE"


# ---------------------------------------------------------------------------
# Summary builders for prompt injection
# ---------------------------------------------------------------------------

def _financials_summary(financials: ExtractedFinancials) -> str:
    if not financials.years:
        return "No financial data extracted."
    latest_yr = sorted(financials.years.keys())[-1]
    yf = financials.years[latest_yr]
    fields = [
        ("Revenue",        yf.revenue),
        ("EBITDA",         yf.ebitda),
        ("Net Profit",     yf.net_profit_after_tax),
        ("Total Debt",     yf.total_financial_debt),
        ("Net Debt",       yf.net_debt),
        ("Cash",           yf.cash_and_equivalents),
        ("Interest Exp.",  yf.interest_expense),
        ("Capex",          yf.capital_expenditure),
        ("FCF",            yf.free_cash_flow),
    ]
    currency = financials.currency or ""
    lines = [f"(Year: {latest_yr}, Currency: {currency})"]
    for label, mv in fields:
        if mv and mv.value is not None:
            lines.append(f"  {label}: {mv.value:,.1f} {currency}")
    return "\n".join(lines)


def _ratio_summary(ratios: list[RatioResult]) -> str:
    if not ratios:
        return "No ratios computed."
    lines = []
    for r in ratios:
        latest = sorted((yr, v) for yr, v in r.values.items() if v is not None)
        latest_str = f"{latest[-1][1]:.2f}" if latest else "N/A"
        bm = f" | Benchmark: {r.benchmark_context}" if r.benchmark_context else ""
        lines.append(
            f"  {r.ratio_name}: {latest_str} | {r.risk_flag.value} | {r.trend.value}{bm}"
        )
    return "\n".join(lines)


def _specialist_summary(findings: Optional[SpecialistFindings]) -> str:
    if not findings:
        return "No specialist module activated."
    lines = [
        f"Greenwashing/Social Risk: {findings.greenwashing_risk_rating.value if findings.greenwashing_risk_rating else 'N/A'}",
        f"Total claims: {findings.total_claims} | Verified: {findings.verified} | "
        f"Unverifiable: {findings.unverifiable} | Fails criteria: {findings.fails_taxonomy} | "
        f"Flagged: {findings.flagged} | Unenforceable: {findings.unenforceable}",
    ]
    material_claims = [c for c in findings.claims_detail if c.status in ("FAILS_TAXONOMY", "FLAGGED", "NON_COMPLIANT")]
    if material_claims:
        lines.append("Key concerns:")
        for c in material_claims[:5]:
            lines.append(f'  [{c.status}] "{c.claim_text[:120]}"')
    return "\n".join(lines)


def _contradiction_summary(contradictions: list[Contradiction]) -> str:
    if not contradictions:
        return "No contradictions detected."
    lines = []
    for c in contradictions[:8]:
        lines.append(
            f"  [{c.severity}] Claim: \"{c.claim_text[:100]}\" | "
            f"Contradicted by: {c.contradicting_data[:100]}"
        )
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Section parser
# ---------------------------------------------------------------------------

_SECTION_PATTERN = re.compile(
    r"^([A-E])\.\s+(.*?)$",
    re.MULTILINE,
)


def _parse_sections(text: str) -> list[ReportSection]:
    """Split the LLM narrative into named ReportSection objects."""
    sections = []
    matches = list(_SECTION_PATTERN.finditer(text))
    for i, match in enumerate(matches):
        title = match.group(2).strip()
        start = match.end()
        end   = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        content = text[start:end].strip()
        sections.append(ReportSection(title=title, content=content))
    # If parsing failed, return the whole text as a single section
    if not sections:
        sections = [ReportSection(title="Risk Report", content=text.strip())]
    return sections


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_report(
    session_id: str,
    financials: ExtractedFinancials,
    loan_classification: LoanClassification,
    ratios: list[RatioResult],
    specialist_findings: Optional[SpecialistFindings] = None,
    contradictions: Optional[list[Contradiction]] = None,
) -> RiskReport:
    """
    Generate the full credit risk memo for a loan application.

    Args:
        session_id:           Upload session identifier.
        financials:           Extracted financial data.
        loan_classification:  Loan type and metadata.
        ratios:               Computed ratio results.
        specialist_findings:  Green/social verifier output (or None).
        contradictions:       Detected contradictions (or None).

    Returns:
        RiskReport — fully populated, ready to be returned by the API.
    """
    contradictions = contradictions or []
    api_key = os.environ.get("GROQ_API_KEY", "")
    if not api_key:
        raise EnvironmentError("GROQ_API_KEY is not set.")

    risk_rating   = _determine_risk_rating(ratios, specialist_findings, contradictions)
    recommendation = _determine_recommendation(risk_rating, ratios)

    logger.info(
        "Generating report: session=%s risk=%s recommendation=%s",
        session_id, risk_rating.value, recommendation,
    )

    user_prompt = _USER_TEMPLATE.format(
        borrower_name=loan_classification.borrower_name or "Unknown Borrower",
        loan_type=loan_classification.loan_type.value,
        loan_amount=(
            f"{loan_classification.loan_amount:,.0f} {loan_classification.loan_currency or ''}"
            if loan_classification.loan_amount else "Not specified"
        ),
        sector=financials.sector or "Unknown",
        risk_rating=risk_rating.value,
        recommendation=recommendation,
        financials_summary=_financials_summary(financials),
        ratio_summary=_ratio_summary(ratios),
        specialist_summary=_specialist_summary(specialist_findings),
        contradiction_summary=_contradiction_summary(contradictions),
    )

    report_text = ""
    import time
    client = Groq(api_key=api_key)
    for attempt in range(3):
        try:
            response = client.chat.completions.create(
                model=_GROQ_MODEL,
                max_tokens=_MAX_TOKENS_REPORT,
                messages=[
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
            )
            report_text = response.choices[0].message.content
            logger.info("Report narrative generated (%d chars)", len(report_text))
            break
        except groq_module.RateLimitError as exc:
            wait = 5 * (attempt + 1)
            logger.warning("Rate limit in report_generator (attempt %d/3), retrying in %ds", attempt + 1, wait)
            time.sleep(wait)
        except groq_module.APIError as exc:
            logger.error("Groq API error in report_generator: %s", exc)
            report_text = f"Report generation failed: {exc}"
            break
    else:
        report_text = "Report generation failed: rate limit exceeded after retries."

    sections = _parse_sections(report_text)

    # Attach contradictions back to specialist_findings if present
    if specialist_findings and contradictions:
        specialist_findings.contradictions = contradictions

    return RiskReport(
        session_id=session_id,
        borrower_name=loan_classification.borrower_name,
        loan_type=loan_classification.loan_type.value,
        loan_amount=loan_classification.loan_amount,
        loan_currency=loan_classification.loan_currency,
        overall_risk_rating=risk_rating,
        recommendation=recommendation,
        ratios=ratios,
        specialist_findings=specialist_findings,
        report_sections=sections,
        report_text=report_text,
        metadata={
            "session_id": session_id,
            "sector": financials.sector,
            "years_extracted": list(financials.years.keys()),
            "covenants_detected": loan_classification.covenants_detected,
            "modules_activated": loan_classification.modules_to_activate,
        },
    )
