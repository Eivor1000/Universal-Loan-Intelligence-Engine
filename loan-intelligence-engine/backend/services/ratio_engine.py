"""
Pure arithmetic ratio calculation engine — no LLM involved.
Computes 10 financial ratios, trend analysis, red flag detection,
and sector benchmarking for each available year.
"""
from typing import List, Dict, Any, Optional
from models.financial_schema import RatioResult
from constants.ratio_thresholds import RATIO_THRESHOLDS


def _get_metric(financial_data: Dict[str, Any], metric: str, year: str) -> Optional[float]:
    try:
        val = financial_data["metrics"][metric][year]["value"]
        return float(val) if val is not None else None
    except (KeyError, TypeError, ValueError):
        return None


def _get_citation(financial_data: Dict[str, Any], metric: str, year: str) -> Optional[str]:
    try:
        m = financial_data["metrics"][metric][year]
        if m.get("value") is None:
            return None
        return f"{m.get('document_filename', 'Unknown')}, Page {m.get('page_number', '?')}, {m.get('section_name', '')}"
    except (KeyError, TypeError):
        return None


def _trend(values: List[Optional[float]]) -> str:
    clean = [v for v in values if v is not None]
    if len(clean) < 2:
        return "INSUFFICIENT_DATA"
    if clean[-1] > clean[0] * 1.05:
        return "DETERIORATING"
    if clean[-1] < clean[0] * 0.95:
        return "IMPROVING"
    return "STABLE"


def _flag(ratio_name: str, values: Dict[str, Optional[float]], higher_is_worse: bool) -> str:
    thresholds = RATIO_THRESHOLDS.get(ratio_name, {})
    red = thresholds.get("red_flag")
    watch = thresholds.get("watch")
    latest_year = sorted(values.keys())[-1] if values else None
    if latest_year is None:
        return "N/A"
    val = values[latest_year]
    if val is None:
        return "N/A"
    if red is not None:
        if (higher_is_worse and val >= red) or (not higher_is_worse and val <= red):
            return "RED_FLAG"
    if watch is not None:
        if (higher_is_worse and val >= watch) or (not higher_is_worse and val <= watch):
            return "WATCH"
    return "OK"


def _benchmark_context(
    ratio_name: str, value: Optional[float], sector: str, benchmarks: Dict
) -> str:
    if value is None:
        return "No benchmark available — value not calculated."
    sector_data = benchmarks.get(sector, benchmarks.get("General", {}))
    ratio_bench = sector_data.get(ratio_name)
    if ratio_bench is None:
        return f"No benchmark data available for {ratio_name} in {sector}."
    median = ratio_bench.get("median")
    p75 = ratio_bench.get("p75")
    parts = [f"{value:.2f}x" if "Ratio" in ratio_name or "Coverage" in ratio_name else f"{value:.1f}%"]
    if median is not None:
        parts.append(f"vs {sector} sector median of {median}")
    if p75 is not None:
        parts.append(f"75th percentile of {p75}")
    return ", ".join(parts)


def compute_ratios(
    financial_data: Dict[str, Any],
    benchmarks: Dict,
    sector: str,
) -> List[RatioResult]:
    years = sorted(financial_data.get("years", []))
    results = []

    def get(metric, year):
        return _get_metric(financial_data, metric, year)

    def cite(metric1, metric2, year):
        c1 = _get_citation(financial_data, metric1, year)
        c2 = _get_citation(financial_data, metric2, year)
        citations = {}
        if c1:
            citations[f"{metric1}_source"] = c1
        if c2 and metric2 != metric1:
            citations[f"{metric2}_source"] = c2
        return citations

    # 1. Debt / EBITDA
    vals = {}
    input_citations = {}
    for y in years:
        debt = get("Total Debt", y)
        ebitda = get("EBITDA", y)
        vals[y] = round(debt / ebitda, 2) if debt is not None and ebitda and ebitda != 0 else None
        input_citations.update(cite("Total Debt", "EBITDA", y))
    latest = vals.get(years[-1]) if years else None
    results.append(RatioResult(
        ratio_name="Debt/EBITDA",
        values=vals,
        trend=_trend(list(vals.values())),
        risk_flag=_flag("Debt/EBITDA", vals, higher_is_worse=True),
        threshold=RATIO_THRESHOLDS.get("Debt/EBITDA", {}).get("red_flag"),
        sector_median=benchmarks.get(sector, {}).get("Debt/EBITDA", {}).get("median"),
        benchmark_context=_benchmark_context("Debt/EBITDA", latest, sector, benchmarks),
        input_citations=input_citations,
    ))

    # 2. Net Debt / EBITDA
    vals = {}
    input_citations = {}
    for y in years:
        nd = get("Net Debt", y)
        ebitda = get("EBITDA", y)
        vals[y] = round(nd / ebitda, 2) if nd is not None and ebitda and ebitda != 0 else None
        input_citations.update(cite("Net Debt", "EBITDA", y))
    latest = vals.get(years[-1]) if years else None
    results.append(RatioResult(
        ratio_name="Net Debt/EBITDA",
        values=vals,
        trend=_trend(list(vals.values())),
        risk_flag=_flag("Net Debt/EBITDA", vals, higher_is_worse=True),
        threshold=RATIO_THRESHOLDS.get("Net Debt/EBITDA", {}).get("red_flag"),
        sector_median=benchmarks.get(sector, {}).get("Net Debt/EBITDA", {}).get("median"),
        benchmark_context=_benchmark_context("Net Debt/EBITDA", latest, sector, benchmarks),
        input_citations=input_citations,
    ))

    # 3. Interest Coverage (EBITDA / Interest Expense) — lower is worse
    vals = {}
    input_citations = {}
    for y in years:
        ebitda = get("EBITDA", y)
        interest = get("Interest Expense", y)
        vals[y] = round(ebitda / interest, 2) if ebitda is not None and interest and interest != 0 else None
        input_citations.update(cite("EBITDA", "Interest Expense", y))
    latest = vals.get(years[-1]) if years else None
    results.append(RatioResult(
        ratio_name="Interest Coverage",
        values=vals,
        trend=_trend(list(vals.values())),
        risk_flag=_flag("Interest Coverage", vals, higher_is_worse=False),
        threshold=RATIO_THRESHOLDS.get("Interest Coverage", {}).get("red_flag"),
        sector_median=benchmarks.get(sector, {}).get("Interest Coverage", {}).get("median"),
        benchmark_context=_benchmark_context("Interest Coverage", latest, sector, benchmarks),
        input_citations=input_citations,
    ))

    # 4. Current Ratio (Current Assets / Current Liabilities) — lower is worse
    vals = {}
    input_citations = {}
    for y in years:
        ca = get("Current Assets", y)
        cl = get("Current Liabilities", y)
        vals[y] = round(ca / cl, 2) if ca is not None and cl and cl != 0 else None
        input_citations.update(cite("Current Assets", "Current Liabilities", y))
    latest = vals.get(years[-1]) if years else None
    results.append(RatioResult(
        ratio_name="Current Ratio",
        values=vals,
        trend=_trend(list(vals.values())),
        risk_flag=_flag("Current Ratio", vals, higher_is_worse=False),
        threshold=RATIO_THRESHOLDS.get("Current Ratio", {}).get("red_flag"),
        sector_median=benchmarks.get(sector, {}).get("Current Ratio", {}).get("median"),
        benchmark_context=_benchmark_context("Current Ratio", latest, sector, benchmarks),
        input_citations=input_citations,
    ))

    # 5. FCF Conversion ((EBITDA - Capex) / EBITDA) — lower is worse
    vals = {}
    input_citations = {}
    for y in years:
        ebitda = get("EBITDA", y)
        capex = get("Capex", y)
        if ebitda is not None and capex is not None and ebitda != 0:
            vals[y] = round((ebitda - capex) / ebitda * 100, 1)
        else:
            vals[y] = None
        input_citations.update(cite("EBITDA", "Capex", y))
    latest = vals.get(years[-1]) if years else None
    results.append(RatioResult(
        ratio_name="FCF Conversion",
        values=vals,
        trend=_trend(list(vals.values())),
        risk_flag=_flag("FCF Conversion", vals, higher_is_worse=False),
        threshold=RATIO_THRESHOLDS.get("FCF Conversion", {}).get("red_flag"),
        sector_median=benchmarks.get(sector, {}).get("FCF Conversion", {}).get("median"),
        benchmark_context=_benchmark_context("FCF Conversion", latest, sector, benchmarks),
        input_citations=input_citations,
    ))

    # 6. Gross Margin (Gross Profit / Revenue) — lower is worse
    vals = {}
    input_citations = {}
    for y in years:
        gp = get("Gross Profit", y)
        rev = get("Revenue", y)
        vals[y] = round(gp / rev * 100, 1) if gp is not None and rev and rev != 0 else None
        input_citations.update(cite("Gross Profit", "Revenue", y))
    latest = vals.get(years[-1]) if years else None
    results.append(RatioResult(
        ratio_name="Gross Margin",
        values=vals,
        trend=_trend(list(vals.values())),
        risk_flag=_flag("Gross Margin", vals, higher_is_worse=False),
        threshold=RATIO_THRESHOLDS.get("Gross Margin", {}).get("red_flag"),
        sector_median=benchmarks.get(sector, {}).get("Gross Margin", {}).get("median"),
        benchmark_context=_benchmark_context("Gross Margin", latest, sector, benchmarks),
        input_citations=input_citations,
    ))

    # 7. EBITDA Margin (EBITDA / Revenue) — lower is worse
    vals = {}
    input_citations = {}
    for y in years:
        ebitda = get("EBITDA", y)
        rev = get("Revenue", y)
        vals[y] = round(ebitda / rev * 100, 1) if ebitda is not None and rev and rev != 0 else None
        input_citations.update(cite("EBITDA", "Revenue", y))
    latest = vals.get(years[-1]) if years else None
    results.append(RatioResult(
        ratio_name="EBITDA Margin",
        values=vals,
        trend=_trend(list(vals.values())),
        risk_flag=_flag("EBITDA Margin", vals, higher_is_worse=False),
        threshold=RATIO_THRESHOLDS.get("EBITDA Margin", {}).get("red_flag"),
        sector_median=benchmarks.get(sector, {}).get("EBITDA Margin", {}).get("median"),
        benchmark_context=_benchmark_context("EBITDA Margin", latest, sector, benchmarks),
        input_citations=input_citations,
    ))

    # 8. Debtor Days (Accounts Receivable / Revenue * 365) — higher is worse
    vals = {}
    input_citations = {}
    for y in years:
        ar = get("Accounts Receivable", y)
        rev = get("Revenue", y)
        vals[y] = round(ar / rev * 365, 1) if ar is not None and rev and rev != 0 else None
        input_citations.update(cite("Accounts Receivable", "Revenue", y))
    latest = vals.get(years[-1]) if years else None
    results.append(RatioResult(
        ratio_name="Debtor Days",
        values=vals,
        trend=_trend(list(vals.values())),
        risk_flag=_flag("Debtor Days", vals, higher_is_worse=True),
        threshold=RATIO_THRESHOLDS.get("Debtor Days", {}).get("red_flag"),
        sector_median=benchmarks.get(sector, {}).get("Debtor Days", {}).get("median"),
        benchmark_context=_benchmark_context("Debtor Days", latest, sector, benchmarks),
        input_citations=input_citations,
    ))

    # 9. Creditor Days (Accounts Payable / COGS * 365) — higher is worse
    vals = {}
    input_citations = {}
    for y in years:
        ap = get("Accounts Payable", y)
        cogs = get("COGS", y)
        vals[y] = round(ap / cogs * 365, 1) if ap is not None and cogs and cogs != 0 else None
        input_citations.update(cite("Accounts Payable", "COGS", y))
    latest = vals.get(years[-1]) if years else None
    results.append(RatioResult(
        ratio_name="Creditor Days",
        values=vals,
        trend=_trend(list(vals.values())),
        risk_flag=_flag("Creditor Days", vals, higher_is_worse=True),
        threshold=RATIO_THRESHOLDS.get("Creditor Days", {}).get("red_flag"),
        sector_median=benchmarks.get(sector, {}).get("Creditor Days", {}).get("median"),
        benchmark_context=_benchmark_context("Creditor Days", latest, sector, benchmarks),
        input_citations=input_citations,
    ))

    # 10. Inventory Days (Inventory / COGS * 365) — higher is worse
    vals = {}
    input_citations = {}
    for y in years:
        inv = get("Inventory", y)
        cogs = get("COGS", y)
        vals[y] = round(inv / cogs * 365, 1) if inv is not None and cogs and cogs != 0 else None
        input_citations.update(cite("Inventory", "COGS", y))
    latest = vals.get(years[-1]) if years else None
    results.append(RatioResult(
        ratio_name="Inventory Days",
        values=vals,
        trend=_trend(list(vals.values())),
        risk_flag=_flag("Inventory Days", vals, higher_is_worse=True),
        threshold=RATIO_THRESHOLDS.get("Inventory Days", {}).get("red_flag"),
        sector_median=benchmarks.get(sector, {}).get("Inventory Days", {}).get("median"),
        benchmark_context=_benchmark_context("Inventory Days", latest, sector, benchmarks),
        input_citations=input_citations,
    ))

    return results
