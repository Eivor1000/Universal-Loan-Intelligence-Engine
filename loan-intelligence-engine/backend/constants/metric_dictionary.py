"""
Fixed definitions for all 18 financial metrics.
These definitions are injected into every extraction prompt to ensure
semantic consistency across years, borrowers, and document labelling styles.
"""

METRIC_DEFINITIONS: dict[str, str] = {
    "Revenue": (
        "Total revenue / turnover / net sales — the top-line income from goods sold or "
        "services rendered before any deductions. Excludes interest income for non-financial companies."
    ),
    "Gross Profit": (
        "Revenue minus Cost of Goods Sold (COGS). Represents profit before operating expenses. "
        "May be labelled 'Gross profit', 'Gross margin (£)', or derived from the income statement."
    ),
    "EBITDA": (
        "Earnings Before Interest, Tax, Depreciation and Amortisation. "
        "If not directly stated, calculate as Operating Profit + D&A. "
        "Use the figure explicitly labelled EBITDA where available."
    ),
    "Operating Profit": (
        "Profit from operations before interest and tax. May be labelled EBIT, "
        "'Operating income', or 'Profit from operations'."
    ),
    "Net Profit": (
        "Profit after all expenses including interest and tax. "
        "May be labelled 'Net income', 'Profit for the year', or 'Net earnings'."
    ),
    "Interest Expense": (
        "Finance costs / interest charges on borrowings. "
        "May be labelled 'Finance costs', 'Net interest expense', or 'Interest payable'."
    ),
    "Capex": (
        "Capital expenditure — cash spent on acquiring or upgrading physical assets. "
        "Found in the cash flow statement under 'Purchase of property, plant and equipment' "
        "or 'Capital expenditure'. Use the absolute (positive) value."
    ),
    "Depreciation and Amortisation": (
        "Non-cash charge for asset wear and reduction in value. "
        "Found in the cash flow statement or notes to accounts."
    ),
    "Total Debt": (
        "All interest-bearing borrowings: short-term borrowings + current portion of long-term debt "
        "+ long-term debt + finance lease liabilities. Excludes trade payables and deferred revenue."
    ),
    "Net Debt": (
        "Total Debt minus Cash and Cash Equivalents. "
        "If not directly stated, calculate from balance sheet. "
        "May be labelled 'Net borrowings' or 'Net financial debt'."
    ),
    "Cash and Cash Equivalents": (
        "Liquid assets: cash, bank balances, and short-term investments with maturity < 3 months. "
        "Found on the balance sheet."
    ),
    "Current Assets": (
        "Total assets expected to be converted to cash within 12 months: "
        "cash, receivables, inventory, prepayments."
    ),
    "Current Liabilities": (
        "Total obligations due within 12 months: trade payables, short-term debt, "
        "accruals, current tax payable."
    ),
    "Total Assets": (
        "Sum of all assets on the balance sheet (current + non-current)."
    ),
    "Total Equity": (
        "Shareholders' equity / net assets. Total Assets minus Total Liabilities. "
        "May be labelled 'Total equity', 'Net assets', or 'Shareholders' funds'."
    ),
    "Accounts Receivable": (
        "Trade debtors / trade receivables — amounts owed by customers for goods or services delivered. "
        "Use the gross figure before any provision for bad debts where available."
    ),
    "Accounts Payable": (
        "Trade creditors / trade payables — amounts owed to suppliers for goods or services received."
    ),
    "Inventory": (
        "Stock of raw materials, work-in-progress, and finished goods. "
        "Found on the balance sheet. May be labelled 'Inventories' or 'Stock'."
    ),
    "COGS": (
        "Cost of Goods Sold / Cost of Sales — direct costs attributable to producing goods sold. "
        "Found on the income statement. May be labelled 'Cost of sales' or 'Cost of revenue'."
    ),
}
