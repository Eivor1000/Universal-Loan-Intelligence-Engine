"""
Pydantic models for the final risk report output.
"""

from typing import Optional, Any
from enum import Enum
from pydantic import BaseModel


class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class RiskFlag(str, Enum):
    RED_FLAG = "RED_FLAG"
    WATCH = "WATCH"
    ACCEPTABLE = "ACCEPTABLE"


class TrendDirection(str, Enum):
    IMPROVING = "IMPROVING"
    STABLE = "STABLE"
    DETERIORATING = "DETERIORATING"


class RatioResult(BaseModel):
    """Calculated result for a single financial ratio."""
    ratio_name: str
    values: dict[str, Optional[float]]
    trend: TrendDirection
    risk_flag: RiskFlag
    threshold: Optional[float] = None
    sector_median: Optional[float] = None
    sector_75th_percentile: Optional[float] = None
    benchmark_context: Optional[str] = None
    input_citations: dict[str, str] = {}


class GreenClaim(BaseModel):
    """A single ESG claim extracted and verified."""
    claim_id: str
    claim_text: str
    claim_type: Optional[str] = None
    metric_mentioned: Optional[float] = None
    metric_unit: Optional[str] = None
    target_year: Optional[int] = None
    source_page: Optional[int] = None
    source_section: Optional[str] = None
    status: str  # VERIFIED | FAILS_TAXONOMY | UNVERIFIABLE | FLAGGED | UNENFORCEABLE
    evidence: Optional[str] = None
    taxonomy_criterion: Optional[str] = None


class Contradiction(BaseModel):
    """A detected contradiction between ESG claims and financial data."""
    claim_text: str
    claim_source: str
    contradicting_data: str
    contradicting_source: str
    severity: str  # MATERIAL | MODERATE | MINOR


class SpecialistFindings(BaseModel):
    """Output from green or social verification module."""
    greenwashing_risk_rating: Optional[RiskLevel] = None
    total_claims: int = 0
    verified: int = 0
    unverifiable: int = 0
    fails_taxonomy: int = 0
    flagged: int = 0
    unenforceable: int = 0
    claims_detail: list[GreenClaim] = []
    contradictions: list[Contradiction] = []


class ReportSection(BaseModel):
    """A single named section of the credit memo."""
    title: str
    content: str


class RiskReport(BaseModel):
    """Full risk report output from the pipeline."""
    session_id: str
    borrower_name: Optional[str] = None
    loan_type: Optional[str] = None
    loan_amount: Optional[float] = None
    loan_currency: Optional[str] = None
    overall_risk_rating: RiskLevel
    recommendation: str  # APPROVE | CONDITIONAL APPROVAL | DECLINE
    ratios: list[RatioResult] = []
    specialist_findings: Optional[SpecialistFindings] = None
    report_sections: list[ReportSection] = []
    report_text: Optional[str] = None
    metadata: dict[str, Any] = {}
