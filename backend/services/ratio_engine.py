"""
Ratio engine — pure-Python financial ratio calculator.

Computes 10 financial ratios from extracted yearly financial data,
applies RED_FLAG / WATCH / ACCEPTABLE logic using the configured thresholds,
and enriches each result with sector benchmark comparisons.

No external API calls are made here; this module is entirely deterministic.

Ratios computed
───────────────
1.  debt_ebitda         = Total Financial Debt / EBITDA
2.  net_debt_ebitda     = Net Debt / EBITDA
3.  interest_coverage   = EBITDA / Interest Expense
4.  current_ratio       = Current Assets / Current Liabilities
5.  fcf_conversion      = Free Cash Flow / EBITDA
6.  gross_margin        = Gross Profit / Revenue  (%)
7.  ebitda_margin       = EBITDA / Revenue  (%)
8.  debtor_days         = Trade Receivables / (Revenue / 365)
9.  creditor_days       = Trade Payables / (COGS / 365)
10. inventory_days      = Inventory / (COGS / 365)

Risk-flag rules
───────────────
Threshold-based ratios (1–5):
  RED_FLAG   — threshold breached AND consecutive deterioration for 2+ years
  WATCH      — threshold breached OR consecutive deterioration for 2+ years (but not both)
  ACCEPTABLE — neither condition

Margin ratios with 3yr trend rule (6–7):
  RED_FLAG   — 3 consecutive years of decline
  WATCH      — 2 consecutive years of decline
  ACCEPTABLE — otherwise

Days ratios with rising-trend rule (8, 10):
  WATCH      — rising for 2+ consecutive years
  ACCEPTABLE — otherwise

Creditor days with sudden-shortening rule (9):
  WATCH      — year-on-year drop > 20% in the most recent year
  ACCEPTABLE — otherwise
"""

import logging
from typing import Optional

from constants.ratio_thresholds import RATIO_THRESHOLDS
from models.financial_schema import ExtractedFinancials, MetricValue, YearlyFinancials
from models.report_schema import RatioResult, RiskFlag, TrendDirection
from services.benchmark_loader import get_ratio_benchmark

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Low-level helpers
# ---------------------------------------------------------------------------

def _val(metric: Optional[MetricValue]) -> Optional[float]:
    """Safely unwrap MetricValue.value."""
    if metric is None:
        return None
    return metric.value


def _citation(metric: Optional[MetricValue]) -> Optional[str]:
    """Build a short citation string from a MetricValue."""
    if metric is None:
        return None
    parts = []
    if metric.document:
        parts.append(metric.document)
    if metric.page:
        parts.append(f"p.{metric.page}")
    if metric.line_item_label:
        parts.append(f'"{metric.line_item_label}"')
    return " ".join(parts) if parts else None


def _safe_div(numerator: Optional[float], denominator: Optional[float]) -> Optional[float]:
    """Divide, returning None if either operand is None or denominator is zero."""
    if numerator is None or denominator is None:
        return None
    if denominator == 0:
        return None
    return numerator / denominator


def _pct(ratio: Optional[float]) -> Optional[float]:
    """Convert a 0–1 ratio to a percentage (multiply by 100)."""
    if ratio is None:
        return None
    return ratio * 100.0


# ---------------------------------------------------------------------------
# Per-year ratio calculation
# ---------------------------------------------------------------------------

def _compute_ratios_for_year(yf: YearlyFinancials) -> dict[str, Optional[float]]:
    """
    Calculate all 10 ratios for a single year.
    Returns a dict of ratio_key -> float|None.
    """
    rev   = _val(yf.revenue)
    ebitda = _val(yf.ebitda)
    gp    = _val(yf.gross_profit)
    debt  = _val(yf.total_financial_debt)
    nd    = _val(yf.net_debt)
    int_  = _val(yf.interest_expense)
    ca    = _val(yf.current_assets)
    cl    = _val(yf.current_liabilities)
    fcf   = _val(yf.free_cash_flow)
    rec   = _val(yf.trade_receivables)
    pay   = _val(yf.trade_payables)
    inv   = _val(yf.inventory)
    cogs  = _val(yf.cost_of_goods_sold)

    return {
        "debt_ebitda":       _safe_div(debt, ebitda),
        "net_debt_ebitda":   _safe_div(nd,   ebitda),
        "interest_coverage": _safe_div(ebitda, int_),
        "current_ratio":     _safe_div(ca,   cl),
        "fcf_conversion":    _safe_div(fcf,  ebitda),
        "gross_margin":      _pct(_safe_div(gp,   rev)),
        "ebitda_margin":     _pct(_safe_div(ebitda, rev)),
        "debtor_days":       _safe_div(rec,  _safe_div(rev,  365.0)),
        "creditor_days":     _safe_div(pay,  _safe_div(cogs, 365.0)),
        "inventory_days":    _safe_div(inv,  _safe_div(cogs, 365.0)),
    }


# ---------------------------------------------------------------------------
# Trend analysis helpers
# ---------------------------------------------------------------------------

def _sorted_years(values: dict[str, Optional[float]]) -> list[tuple[str, float]]:
    """Return (year_label, value) sorted ascending by year, excluding None values."""
    result = []
    for yr, v in values.items():
        if v is not None:
            try:
                result.append((yr, float(v)))
            except (TypeError, ValueError):
                pass
    return sorted(result, key=lambda x: x[0])


def _detect_trend(sorted_vals: list[tuple[str, float]], breach_direction: Optional[str]) -> TrendDirection:
    """
    Determine overall trend direction across the available data points.

    For 'above' ratios (bad when high):  falling = IMPROVING, rising = DETERIORATING.
    For 'below' ratios (bad when low):   rising = IMPROVING, falling = DETERIORATING.
    For margin/days ratios (no absolute direction): use raw directional change.
    """
    if len(sorted_vals) < 2:
        return TrendDirection.STABLE

    first_val = sorted_vals[0][1]
    last_val  = sorted_vals[-1][1]
    delta     = last_val - first_val

    if abs(delta) < 1e-9:
        return TrendDirection.STABLE

    if breach_direction == "above":
        # High is bad
        return TrendDirection.DETERIORATING if delta > 0 else TrendDirection.IMPROVING
    elif breach_direction == "below":
        # Low is bad
        return TrendDirection.DETERIORATING if delta < 0 else TrendDirection.IMPROVING
    else:
        # Margin / days — return raw direction
        return TrendDirection.DETERIORATING if delta < 0 else TrendDirection.IMPROVING


def _consecutive_decline_count(sorted_vals: list[tuple[str, float]]) -> int:
    """
    Count the length of the most recent consecutive declining streak.
    'Declining' means each year's value is strictly lower than the previous.
    """
    if len(sorted_vals) < 2:
        return 0
    streak = 0
    for i in range(len(sorted_vals) - 1, 0, -1):
        if sorted_vals[i][1] < sorted_vals[i - 1][1]:
            streak += 1
        else:
            break
    return streak


def _consecutive_rise_count(sorted_vals: list[tuple[str, float]]) -> int:
    """Count most recent consecutive rising streak."""
    if len(sorted_vals) < 2:
        return 0
    streak = 0
    for i in range(len(sorted_vals) - 1, 0, -1):
        if sorted_vals[i][1] > sorted_vals[i - 1][1]:
            streak += 1
        else:
            break
    return streak


def _consecutive_deterioration_count(
    sorted_vals: list[tuple[str, float]],
    breach_direction: str,
) -> int:
    """
    Count the most recent consecutive years where the ratio moved in the bad direction.
    For 'above' ratios: deterioration = each year higher than previous.
    For 'below' ratios: deterioration = each year lower than previous.
    """
    if breach_direction == "above":
        return _consecutive_rise_count(sorted_vals)
    return _consecutive_decline_count(sorted_vals)


# ---------------------------------------------------------------------------
# Risk flag determination
# ---------------------------------------------------------------------------

def _flag_threshold_based(
    sorted_vals: list[tuple[str, float]],
    threshold: float,
    breach_direction: str,
) -> RiskFlag:
    """RED_FLAG / WATCH / ACCEPTABLE for threshold-based ratios."""
    if not sorted_vals:
        return RiskFlag.ACCEPTABLE

    latest_val = sorted_vals[-1][1]
    breached   = (
        (breach_direction == "above" and latest_val > threshold)
        or (breach_direction == "below" and latest_val < threshold)
    )
    detn_streak = _consecutive_deterioration_count(sorted_vals, breach_direction)
    deteriorating_trend = detn_streak >= 2

    if breached and deteriorating_trend:
        return RiskFlag.RED_FLAG
    if breached or deteriorating_trend:
        return RiskFlag.WATCH
    return RiskFlag.ACCEPTABLE


def _flag_3yr_decline(sorted_vals: list[tuple[str, float]]) -> RiskFlag:
    """RED_FLAG on 3 consecutive years of decline; WATCH on 2; else ACCEPTABLE."""
    streak = _consecutive_decline_count(sorted_vals)
    if streak >= 3:
        return RiskFlag.RED_FLAG
    if streak >= 2:
        return RiskFlag.WATCH
    return RiskFlag.ACCEPTABLE


def _flag_rising_trend(sorted_vals: list[tuple[str, float]]) -> RiskFlag:
    """WATCH on 2+ consecutive rising years; else ACCEPTABLE."""
    streak = _consecutive_rise_count(sorted_vals)
    if streak >= 2:
        return RiskFlag.WATCH
    return RiskFlag.ACCEPTABLE


def _flag_sudden_shortening(sorted_vals: list[tuple[str, float]]) -> RiskFlag:
    """WATCH if the most recent year shows a >20% YoY drop."""
    if len(sorted_vals) < 2:
        return RiskFlag.ACCEPTABLE
    prev  = sorted_vals[-2][1]
    latest = sorted_vals[-1][1]
    if prev > 0 and ((prev - latest) / prev) > 0.20:
        return RiskFlag.WATCH
    return RiskFlag.ACCEPTABLE


def _determine_flag(
    ratio_key: str,
    sorted_vals: list[tuple[str, float]],
    config: dict,
) -> RiskFlag:
    """Route to the correct flag logic based on the ratio's configuration."""
    threshold       = config.get("threshold")
    breach_dir      = config.get("breach_direction")
    trend_rule      = config.get("trend_rule")

    if threshold is not None and breach_dir is not None:
        return _flag_threshold_based(sorted_vals, threshold, breach_dir)

    if trend_rule == "3yr_decline_red_flag":
        return _flag_3yr_decline(sorted_vals)

    if trend_rule == "rising_trend_watch":
        return _flag_rising_trend(sorted_vals)

    if trend_rule == "sudden_shortening_watch":
        return _flag_sudden_shortening(sorted_vals)

    return RiskFlag.ACCEPTABLE


# ---------------------------------------------------------------------------
# Benchmark context builder
# ---------------------------------------------------------------------------

def _benchmark_context(
    ratio_key: str,
    sector: Optional[str],
    latest_val: Optional[float],
    config: dict,
) -> tuple[Optional[float], Optional[float], Optional[str]]:
    """
    Return (sector_median, sector_p75_or_p25, benchmark_context_string).
    Returns (None, None, None) when no sector is provided.
    """
    if not sector:
        return None, None, None

    bm = get_ratio_benchmark(sector, ratio_key)
    median = bm.get("median")
    p75    = bm.get("p75")
    p25    = bm.get("p25")

    unit   = config.get("unit", "")
    label  = config.get("label", ratio_key)

    if median is None:
        return None, None, None

    # Pick the directional percentile: p75 for 'above bad' ratios, p25 for 'below bad'
    peer_pct = p75 if config.get("breach_direction") == "above" else p25

    context_parts = [f"Sector median ({sector}): {median:.2f}{unit}"]
    if peer_pct is not None:
        direction_label = "75th pct" if config.get("breach_direction") == "above" else "25th pct"
        context_parts.append(f"{direction_label}: {peer_pct:.2f}{unit}")
    if latest_val is not None:
        context_parts.append(f"Borrower latest: {latest_val:.2f}{unit}")

    return median, peer_pct, " | ".join(context_parts)


# ---------------------------------------------------------------------------
# Citation collection helpers
# ---------------------------------------------------------------------------

_RATIO_INPUT_METRICS: dict[str, list[str]] = {
    "debt_ebitda":       ["total_financial_debt", "ebitda"],
    "net_debt_ebitda":   ["net_debt", "ebitda"],
    "interest_coverage": ["ebitda", "interest_expense"],
    "current_ratio":     ["current_assets", "current_liabilities"],
    "fcf_conversion":    ["free_cash_flow", "ebitda"],
    "gross_margin":      ["gross_profit", "revenue"],
    "ebitda_margin":     ["ebitda", "revenue"],
    "debtor_days":       ["trade_receivables", "revenue"],
    "creditor_days":     ["trade_payables", "cost_of_goods_sold"],
    "inventory_days":    ["inventory", "cost_of_goods_sold"],
}


def _collect_citations(
    ratio_key: str,
    years_data: dict[str, YearlyFinancials],
) -> dict[str, str]:
    """Build a dict of year -> citation string for the inputs of a given ratio."""
    metric_keys = _RATIO_INPUT_METRICS.get(ratio_key, [])
    citations: dict[str, str] = {}
    for yr, yf in years_data.items():
        parts = []
        for mk in metric_keys:
            metric = getattr(yf, mk, None)
            c = _citation(metric)
            if c:
                parts.append(f"{mk}: {c}")
        if parts:
            citations[yr] = "; ".join(parts)
    return citations


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def compute_ratios(
    financials: ExtractedFinancials,
) -> list[RatioResult]:
    """
    Compute all 10 financial ratios from extracted financials and apply
    risk-flag logic and benchmark comparisons.

    Args:
        financials: Validated ExtractedFinancials from the financial extractor.

    Returns:
        List of RatioResult objects — one per ratio, ordered as in RATIO_THRESHOLDS.
    """
    if not financials.years:
        logger.warning("compute_ratios called with empty financials — returning empty list.")
        return []

    sector = financials.sector

    # Compute per-year values for every ratio
    per_year_values: dict[str, dict[str, Optional[float]]] = {}
    for yr_label, yr_data in financials.years.items():
        per_year_values[yr_label] = _compute_ratios_for_year(yr_data)

    results: list[RatioResult] = []

    for ratio_key, config in RATIO_THRESHOLDS.items():
        # Collect values across years
        year_values: dict[str, Optional[float]] = {
            yr: per_year_values[yr].get(ratio_key)
            for yr in per_year_values
        }

        sorted_vals = _sorted_years(year_values)
        latest_val  = sorted_vals[-1][1] if sorted_vals else None

        trend = _detect_trend(sorted_vals, config.get("breach_direction"))
        flag  = _determine_flag(ratio_key, sorted_vals, config)

        sector_median, sector_pct, bm_context = _benchmark_context(
            ratio_key, sector, latest_val, config
        )

        citations = _collect_citations(ratio_key, financials.years)

        logger.debug(
            "Ratio %s: latest=%.3f flag=%s trend=%s",
            ratio_key,
            latest_val if latest_val is not None else float("nan"),
            flag.value,
            trend.value,
        )

        results.append(
            RatioResult(
                ratio_name=config.get("label", ratio_key),
                values=year_values,
                trend=trend,
                risk_flag=flag,
                threshold=config.get("threshold"),
                sector_median=sector_median,
                sector_75th_percentile=sector_pct,
                benchmark_context=bm_context,
                input_citations=citations,
            )
        )

    logger.info(
        "Ratio engine complete: %d ratios, %d RED_FLAG, %d WATCH",
        len(results),
        sum(1 for r in results if r.risk_flag == RiskFlag.RED_FLAG),
        sum(1 for r in results if r.risk_flag == RiskFlag.WATCH),
    )

    return results
