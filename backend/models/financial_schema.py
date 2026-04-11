"""
Pydantic models for structured financial data extracted from documents.
Each metric value carries a mandatory citation (page, label, document).
"""

from typing import Optional
from pydantic import BaseModel


class MetricValue(BaseModel):
    """A single extracted financial metric with its source citation."""
    value: Optional[float] = None
    currency: Optional[str] = None
    page: Optional[int] = None
    line_item_label: Optional[str] = None
    document: Optional[str] = None
    note: Optional[str] = None


class YearlyFinancials(BaseModel):
    """All extracted metrics for a single financial year."""
    revenue: Optional[MetricValue] = None
    ebitda: Optional[MetricValue] = None
    ebit: Optional[MetricValue] = None
    net_profit_after_tax: Optional[MetricValue] = None
    gross_profit: Optional[MetricValue] = None
    total_financial_debt: Optional[MetricValue] = None
    cash_and_equivalents: Optional[MetricValue] = None
    net_debt: Optional[MetricValue] = None
    interest_expense: Optional[MetricValue] = None
    capital_expenditure: Optional[MetricValue] = None
    cash_flow_from_operations: Optional[MetricValue] = None
    free_cash_flow: Optional[MetricValue] = None
    current_assets: Optional[MetricValue] = None
    current_liabilities: Optional[MetricValue] = None
    trade_receivables: Optional[MetricValue] = None
    inventory: Optional[MetricValue] = None
    trade_payables: Optional[MetricValue] = None
    depreciation_and_amortisation: Optional[MetricValue] = None
    cost_of_goods_sold: Optional[MetricValue] = None


class ExtractedFinancials(BaseModel):
    """Financial data extracted across all years from one or more documents."""
    years: dict[str, YearlyFinancials]
    company_name: Optional[str] = None
    currency: Optional[str] = None
    sector: Optional[str] = None
    extraction_errors: list[str] = []
