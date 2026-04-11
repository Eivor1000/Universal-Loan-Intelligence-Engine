from pydantic import BaseModel
from typing import Optional


class LoanClassification(BaseModel):
    loan_type: str
    borrower_name: str
    loan_amount: Optional[float] = None
    loan_currency: Optional[str] = None
    sector: str
    classification_clause: str
    classification_reasoning: str
