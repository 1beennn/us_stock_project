"""Stock candidate filtering rules."""

from __future__ import annotations

import pandas as pd

from .config import (
    MAX_SPREAD_PCT,
    MIN_DOLLAR_VOLUME,
    MIN_PRE_MARKET_GAP_PCT,
    MIN_PRICE,
    MIN_RVOL,
)
from .model_formulas import calculate_dollar_volume, calculate_rvol, calculate_spread_pct
from .utils import latest_rows_by_symbol


FILTER_OUTPUT_COLUMNS = [
    "symbol",
    "datetime",
    "sector",
    "close",
    "volume",
    "dollar_volume",
    "relative_volume",
    "spread_pct",
    "pre_market_gap_pct",
    "high_breakout",
    "filter_passed",
    "filter_reason",
]


def filter_candidates(price_data: pd.DataFrame) -> pd.DataFrame:
    """Filter latest rows into short-term candidate stocks."""
    if price_data.empty:
        return pd.DataFrame(columns=FILTER_OUTPUT_COLUMNS)

    latest = latest_rows_by_symbol(price_data)
    latest = latest.copy()
    if "dollar_volume" not in latest.columns:
        latest["dollar_volume"] = latest.apply(
            lambda row: calculate_dollar_volume(row.get("close"), row.get("volume")),
            axis=1,
        )
    if "spread_pct" not in latest.columns:
        latest["spread_pct"] = latest.apply(
            lambda row: calculate_spread_pct(row.get("bid"), row.get("ask"), row.get("close")),
            axis=1,
        )
    if "relative_volume" not in latest.columns:
        latest["relative_volume"] = latest.apply(
            lambda row: calculate_rvol(row.get("volume"), row.get("avg_volume")),
            axis=1,
        )
    latest["high_breakout"] = latest.get("high_breakout", False).fillna(False).astype(bool)

    rows = []
    for _, row in latest.iterrows():
        checks = {
            "price_above_5": row["close"] >= MIN_PRICE,
            "dollar_volume_above_50m": row["dollar_volume"] >= MIN_DOLLAR_VOLUME,
            "rvol_above_2": row["relative_volume"] >= MIN_RVOL,
            "spread_below_0_5pct": row["spread_pct"] <= MAX_SPREAD_PCT,
            "gap_or_breakout": (
                row["pre_market_gap_pct"] >= MIN_PRE_MARKET_GAP_PCT or bool(row["high_breakout"])
            ),
        }
        failed = [name for name, passed in checks.items() if not passed]
        filter_passed = not failed
        reason = "passed basic filter" if filter_passed else "failed: " + ", ".join(failed)
        enriched = row.to_dict()
        enriched["filter_passed"] = filter_passed
        enriched["filter_reason"] = reason
        rows.append(enriched)

    filtered = pd.DataFrame(rows)
    candidates = filtered[filtered["filter_passed"]].copy()
    if candidates.empty:
        return pd.DataFrame(columns=list(dict.fromkeys(FILTER_OUTPUT_COLUMNS + list(filtered.columns))))
    return candidates.reset_index(drop=True)
