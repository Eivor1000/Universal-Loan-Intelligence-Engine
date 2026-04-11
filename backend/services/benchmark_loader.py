"""
Benchmark loader — reads Damodaran sector benchmark data from benchmarks.json.
Returns sector medians and percentiles for ratio comparison.
Falls back to cross-sector medians if the sector is not found.
"""

import json
import os
from typing import Optional

_BENCHMARKS_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "benchmarks.json")

_cache: Optional[dict] = None


def _load() -> dict:
    """Load and cache the benchmarks JSON file."""
    global _cache
    if _cache is None:
        with open(_BENCHMARKS_PATH, "r", encoding="utf-8") as f:
            _cache = json.load(f)
    return _cache


def get_benchmarks(sector: str) -> dict:
    """
    Returns the benchmark ratios dict for the given sector.
    Falls back to _cross_sector_fallback if the sector is not found.

    Args:
        sector: Sector name matching a key in benchmarks.json (e.g., "Manufacturing")

    Returns:
        Dict of ratio_key -> {median, p75/p25} values
    """
    data = _load()
    if sector in data:
        return data[sector]
    return data.get("_cross_sector_fallback", {})


def get_ratio_benchmark(sector: str, ratio_key: str) -> dict:
    """
    Returns the benchmark entry for a single ratio in a given sector.

    Args:
        sector:    Sector name (e.g., "Retail")
        ratio_key: Ratio key matching benchmarks.json (e.g., "debt_ebitda")

    Returns:
        Dict with "median" and "p75" or "p25" keys (values may be None for N/A sectors)
    """
    sector_data = get_benchmarks(sector)
    return sector_data.get(ratio_key, {"median": None, "p75": None, "p25": None})


def list_available_sectors() -> list[str]:
    """Returns all sector names available in the benchmark data (excluding fallback key)."""
    data = _load()
    return [k for k in data.keys() if not k.startswith("_")]
