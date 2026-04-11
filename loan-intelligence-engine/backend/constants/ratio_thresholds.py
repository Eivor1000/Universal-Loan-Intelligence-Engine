"""
Red flag and watch thresholds for each of the 10 financial ratios.
These are used by the pure arithmetic ratio engine — no LLM involvement.

For 'higher_is_worse' ratios (Debt/EBITDA, Net Debt/EBITDA, Debtor Days,
Creditor Days, Inventory Days): exceeding the threshold triggers the flag.

For 'lower_is_worse' ratios (Interest Coverage, Current Ratio, FCF
Conversion, Gross Margin, EBITDA Margin): falling below the threshold
triggers the flag.
"""

RATIO_THRESHOLDS: dict[str, dict] = {
    # ── Leverage ──────────────────────────────────────────────────────────────
    "Debt/EBITDA": {
        "red_flag": 5.0,   # > 5.0x → RED_FLAG
        "watch": 4.0,      # > 4.0x → WATCH
        "higher_is_worse": True,
    },
    "Net Debt/EBITDA": {
        "red_flag": 4.5,
        "watch": 3.5,
        "higher_is_worse": True,
    },
    # ── Debt Service ──────────────────────────────────────────────────────────
    "Interest Coverage": {
        "red_flag": 1.5,   # < 1.5x → RED_FLAG
        "watch": 2.5,      # < 2.5x → WATCH
        "higher_is_worse": False,
    },
    # ── Liquidity ─────────────────────────────────────────────────────────────
    "Current Ratio": {
        "red_flag": 0.8,   # < 0.8x → RED_FLAG
        "watch": 1.0,
        "higher_is_worse": False,
    },
    # ── Cash Generation ───────────────────────────────────────────────────────
    "FCF Conversion": {
        "red_flag": 20.0,  # < 20% → RED_FLAG
        "watch": 40.0,
        "higher_is_worse": False,
    },
    # ── Profitability ─────────────────────────────────────────────────────────
    "Gross Margin": {
        "red_flag": 10.0,  # < 10% → RED_FLAG
        "watch": 20.0,
        "higher_is_worse": False,
    },
    "EBITDA Margin": {
        "red_flag": 5.0,   # < 5% → RED_FLAG
        "watch": 10.0,
        "higher_is_worse": False,
    },
    # ── Working Capital ───────────────────────────────────────────────────────
    "Debtor Days": {
        "red_flag": 90,    # > 90 days → RED_FLAG
        "watch": 60,
        "higher_is_worse": True,
    },
    "Creditor Days": {
        "red_flag": 120,
        "watch": 90,
        "higher_is_worse": True,
    },
    "Inventory Days": {
        "red_flag": 180,
        "watch": 120,
        "higher_is_worse": True,
    },
}
