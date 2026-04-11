"""
Cross-document contradiction detector.
Identifies mathematical impossibilities between ESG/social claims and
financial statement data (e.g. claimed capex investment exceeding total
reported capex for that year).
"""
from typing import List, Dict, Any
from models.report_schema import Contradiction


def detect_contradictions(
    documents: List[Dict[str, Any]],
    financial_data: Dict[str, Any],
) -> List[Contradiction]:
    """
    Compare monetary ESG claims against extracted financial data.
    Returns a list of Contradiction objects for any discrepancies found.
    """
    contradictions = []
    metrics = financial_data.get("metrics", {})
    years = financial_data.get("years", [])

    # Build a quick lookup: metric -> year -> value
    def get_metric(metric: str, year: str):
        try:
            return financial_data["metrics"][metric][year]["value"]
        except (KeyError, TypeError):
            return None

    # Scan all non-financial documents for monetary claims
    for doc in documents:
        name_lower = doc["filename"].lower()
        is_financial = any(k in name_lower for k in ["annual", "financial", "report", "accounts"])
        if is_financial:
            continue

        for page in doc.get("pages", []):
            text = page.get("text", "")
            # Look for patterns like "invested £X million in renewable energy"
            import re
            patterns = [
                r"(?:invested|allocated|spent|capital expenditure of|capex of)\s+[£$€]?\s*([\d,\.]+)\s*(?:million|bn|billion|m\b)",
            ]
            for pat in patterns:
                for match in re.finditer(pat, text, re.IGNORECASE):
                    claimed_str = match.group(1).replace(",", "")
                    try:
                        claimed_value = float(claimed_str)
                    except ValueError:
                        continue

                    # Check against capex in each year
                    for year in years:
                        capex = get_metric("Capex", year)
                        if capex is not None and claimed_value > capex * 1.0:
                            contradictions.append(Contradiction(
                                claim_text=match.group(0),
                                claim_document=doc["filename"],
                                claim_page=page["page_num"],
                                financial_metric="Capex",
                                financial_year=year,
                                claimed_value=claimed_value,
                                reported_value=capex,
                                explanation=(
                                    f"ESG document claims {claimed_value:.1f}m investment which "
                                    f"equals or exceeds total reported Capex of {capex:.1f}m "
                                    f"in {year}, making the claim implausible."
                                ),
                            ))

    return contradictions
