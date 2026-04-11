from pydantic import BaseModel
from typing import Optional, List, Dict


class GreenClaim(BaseModel):
    claim_text: str
    document_filename: str
    page_number: Optional[int] = None
    eu_taxonomy_objective: str
    screening_criterion_applied: str
    verdict: str  # PASS | FAIL | UNVERIFIABLE
    verdict_reasoning: str
    monetary_figure_claimed: Optional[float] = None
    monetary_figure_currency: Optional[str] = None
    has_binding_covenant: bool = False
    covenant_clause: Optional[str] = None


class GreenVerificationResult(BaseModel):
    claims: List[GreenClaim]
    greenwashing_risk: str  # HIGH | MEDIUM | LOW


class SocialClaim(BaseModel):
    claim_text: str
    document_filename: str
    page_number: Optional[int] = None
    social_objective: str
    financial_allocation_found: bool = False
    financial_allocation_amount: Optional[float] = None
    financial_allocation_currency: Optional[str] = None
    has_binding_covenant: bool = False
    covenant_clause: Optional[str] = None
    verdict: str  # VERIFIED | PARTIALLY_VERIFIED | UNVERIFIED
    verdict_reasoning: str


class SocialVerificationResult(BaseModel):
    claims: List[SocialClaim]
    overall_assessment: str


class Contradiction(BaseModel):
    claim_text: str
    claim_document: str
    claim_page: int
    financial_metric: str
    financial_year: str
    claimed_value: float
    reported_value: float
    explanation: str


class CreditMemo(BaseModel):
    overall_risk_rating: str  # HIGH | MEDIUM | LOW
    sections: Dict[str, str]
