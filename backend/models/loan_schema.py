"""
Pydantic models for loan type classification output.
"""

from typing import Optional
from enum import Enum
from pydantic import BaseModel


class LoanType(str, Enum):
    GENERAL_CORPORATE = "GENERAL_CORPORATE"
    GREEN_LOAN = "GREEN_LOAN"
    SOCIAL_LOAN = "SOCIAL_LOAN"
    REAL_ESTATE = "REAL_ESTATE"
    TRADE_FINANCE = "TRADE_FINANCE"
    SME = "SME"
    INFRASTRUCTURE = "INFRASTRUCTURE"


class ConfidenceLevel(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class LoanClassification(BaseModel):
    """Output of the loan type classification step."""
    loan_type: LoanType
    confidence: ConfidenceLevel
    basis: str
    clause_reference: Optional[str] = None
    modules_to_activate: list[str] = []
    loan_amount: Optional[float] = None
    loan_currency: Optional[str] = None
    covenants_detected: list[str] = []
    borrower_name: Optional[str] = None
    classification_error: Optional[str] = None
