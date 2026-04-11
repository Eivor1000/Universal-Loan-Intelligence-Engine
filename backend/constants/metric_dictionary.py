"""
Fixed financial metric dictionary.

These definitions are the single source of truth for all financial extractions.
This dictionary is injected into every LLM extraction prompt to ensure that
metric definitions never change between years, borrowers, or documents —
even if a company's own labelling of line items changes between annual reports.
"""

METRIC_DICTIONARY: dict[str, str] = {
    "revenue": (
        "Net turnover or total sales revenue. Exclude VAT. "
        "Use the consolidated income statement figure. "
        "Do not use gross revenue if a net revenue figure is disclosed."
    ),
    "ebitda": (
        "Operating Profit (EBIT) plus Depreciation and Amortisation. "
        "If reported directly as 'Adjusted EBITDA', use that only if it explicitly "
        "excludes one-off or exceptional items. "
        "Do not use EBITDA figures that include share-based compensation add-backs "
        "unless no other figure is available."
    ),
    "ebit": (
        "Operating profit before interest and tax. "
        "Exclude exceptional items unless unavoidable. "
        "Also referred to as 'Operating Profit' or 'Profit from Operations'."
    ),
    "net_profit_after_tax": (
        "Profit for the year attributable to equity holders of the parent. "
        "Use the figure from the consolidated income statement. "
        "Exclude minority interest / non-controlling interest portions."
    ),
    "gross_profit": (
        "Revenue minus Cost of Goods Sold (or Cost of Sales). "
        "Take directly from the income statement. "
        "Do not compute if not separately disclosed."
    ),
    "total_financial_debt": (
        "Sum of all interest-bearing borrowings: short-term bank debt + "
        "long-term borrowings + finance lease liabilities. "
        "Exclude trade payables, deferred revenue, and provisions. "
        "Include only debt that carries explicit interest or finance charges."
    ),
    "cash_and_equivalents": (
        "Cash at bank plus short-term liquid investments with maturity under 3 months. "
        "Take from the balance sheet. "
        "Exclude restricted cash unless specifically noted as freely available."
    ),
    "net_debt": (
        "Total Financial Debt minus Cash and Cash Equivalents. "
        "Compute from the two figures above. "
        "Net Debt can be negative (meaning net cash position)."
    ),
    "interest_expense": (
        "Finance costs or interest payable on borrowings from the income statement. "
        "Exclude unwinding of discount on provisions, lease interest if IFRS 16 "
        "is material and separately disclosed, and notional interest on pension liabilities."
    ),
    "capital_expenditure": (
        "Cash paid for purchase of property, plant, equipment, and intangible assets. "
        "Take from the cash flow statement (investing activities section). "
        "Include both maintenance and expansion capex. "
        "Exclude acquisitions of subsidiaries or businesses."
    ),
    "cash_flow_from_operations": (
        "Net cash generated from operating activities per the cash flow statement. "
        "Use the figure before any investing or financing cash flows. "
        "This is typically labelled 'Net cash from operating activities' or "
        "'Cash generated from operations'."
    ),
    "free_cash_flow": (
        "Cash Flow from Operations minus Capital Expenditure. "
        "Compute from the two figures above. "
        "Do not use a company's own 'Free Cash Flow' definition unless it matches this formula exactly."
    ),
    "current_assets": (
        "Total current assets from the balance sheet. "
        "Includes cash, trade receivables, inventory, prepayments, and other short-term assets."
    ),
    "current_liabilities": (
        "Total current liabilities from the balance sheet. "
        "Includes trade payables, short-term borrowings, accruals, and current tax payable."
    ),
    "trade_receivables": (
        "Trade debtors or accounts receivable from the balance sheet. "
        "Use the net figure after provision for bad debts. "
        "Exclude other receivables and prepayments."
    ),
    "inventory": (
        "Stock or inventories from the balance sheet. "
        "Use the total inventories figure. "
        "Include raw materials, work in progress, and finished goods."
    ),
    "trade_payables": (
        "Trade creditors or accounts payable from the balance sheet. "
        "Exclude other payables, accruals, and deferred income."
    ),
    "depreciation_and_amortisation": (
        "Total depreciation and amortisation charge for the period. "
        "Take from either the income statement notes or the cash flow statement "
        "(where it appears as an add-back to operating profit). "
        "Include amortisation of intangible assets."
    ),
    "cost_of_goods_sold": (
        "Cost of sales or cost of goods sold from the income statement. "
        "Also labelled as 'Cost of Revenue' or 'Direct Costs'. "
        "Use only if separately disclosed; do not estimate."
    ),
}


def get_metric_definitions_prompt() -> str:
    """
    Returns the metric dictionary as a formatted string for inclusion in LLM prompts.
    This ensures every extraction call uses identical definitions.
    """
    lines = ["FINANCIAL METRIC DEFINITIONS (use these exclusively):\n"]
    for key, definition in METRIC_DICTIONARY.items():
        label = key.replace("_", " ").upper()
        lines.append(f"{label}:\n  {definition}\n")
    return "\n".join(lines)
