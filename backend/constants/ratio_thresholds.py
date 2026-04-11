"""
Red flag thresholds and watch levels for each financial ratio.

Rules applied by the ratio engine:
- RED_FLAG:  ratio breaches threshold AND trend has deteriorated for 2+ consecutive years
- WATCH:     threshold breached but trend improving, OR trend deteriorating but threshold not yet breached
- ACCEPTABLE: neither condition applies
"""

from typing import Optional


# Each entry: (threshold_value, breach_direction, watch_rule)
# breach_direction: "above" means breaching = ratio > threshold (bad if high)
#                   "below" means breaching = ratio < threshold (bad if low)
# watch_rule:       "trend_3yr_decline" triggers WATCH when 3-year decline detected even without threshold breach

RATIO_THRESHOLDS: dict[str, dict] = {
    "debt_ebitda": {
        "label": "Debt/EBITDA",
        "threshold": 4.0,
        "breach_direction": "above",
        "unit": "x",
        "description": "Total Financial Debt divided by EBITDA",
        "watch_note": "Rising trajectory toward threshold warrants monitoring",
    },
    "net_debt_ebitda": {
        "label": "Net Debt/EBITDA",
        "threshold": 3.5,
        "breach_direction": "above",
        "unit": "x",
        "description": "Net Debt divided by EBITDA",
        "watch_note": "Positive trajectory still acceptable if below threshold",
    },
    "interest_coverage": {
        "label": "Interest Coverage",
        "threshold": 2.0,
        "breach_direction": "below",
        "unit": "x",
        "description": "EBITDA divided by Interest Expense",
        "watch_note": "Declining trend even above threshold is a watch signal",
    },
    "current_ratio": {
        "label": "Current Ratio",
        "threshold": 1.0,
        "breach_direction": "below",
        "unit": "x",
        "description": "Current Assets divided by Current Liabilities",
        "watch_note": "Below 1.2x warrants watch in cyclical sectors",
    },
    "fcf_conversion": {
        "label": "FCF Conversion",
        "threshold": 0.60,
        "breach_direction": "below",
        "unit": "%",
        "description": "Free Cash Flow divided by EBITDA",
        "watch_note": "Sustained below 60% signals working capital or capex pressure",
    },
    "gross_margin": {
        "label": "Gross Margin",
        "threshold": None,  # No absolute threshold — flag on 3-year sustained decline
        "breach_direction": None,
        "unit": "%",
        "description": "Gross Profit divided by Revenue",
        "watch_note": "3-year consecutive decline triggers RED_FLAG regardless of level",
        "trend_rule": "3yr_decline_red_flag",
    },
    "ebitda_margin": {
        "label": "EBITDA Margin",
        "threshold": None,  # No absolute threshold — flag on 3-year sustained decline
        "breach_direction": None,
        "unit": "%",
        "description": "EBITDA divided by Revenue",
        "watch_note": "3-year consecutive decline triggers RED_FLAG regardless of level",
        "trend_rule": "3yr_decline_red_flag",
    },
    "debtor_days": {
        "label": "Debtor Days",
        "threshold": None,  # Flag on rising trend
        "breach_direction": None,
        "unit": "days",
        "description": "Trade Receivables divided by (Revenue / 365)",
        "watch_note": "Rising trend over 2+ years signals collection deterioration",
        "trend_rule": "rising_trend_watch",
    },
    "creditor_days": {
        "label": "Creditor Days",
        "threshold": None,  # Flag on sudden shortening
        "breach_direction": None,
        "unit": "days",
        "description": "Trade Payables divided by (COGS / 365)",
        "watch_note": "Sudden material shortening may signal supplier pressure",
        "trend_rule": "sudden_shortening_watch",
    },
    "inventory_days": {
        "label": "Inventory Days",
        "threshold": None,  # Flag on rising trend
        "breach_direction": None,
        "unit": "days",
        "description": "Inventory divided by (COGS / 365)",
        "watch_note": "Rising trend signals build-up or demand weakness",
        "trend_rule": "rising_trend_watch",
    },
}


def get_threshold(ratio_key: str) -> Optional[float]:
    """Returns the numeric threshold for a given ratio key, or None if trend-based."""
    config = RATIO_THRESHOLDS.get(ratio_key, {})
    return config.get("threshold")


def get_breach_direction(ratio_key: str) -> Optional[str]:
    """Returns 'above' or 'below' for the bad direction of breach, or None."""
    config = RATIO_THRESHOLDS.get(ratio_key, {})
    return config.get("breach_direction")
