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
    latest["dollar_volume"] = latest.get("dollar_volume", latest["close"] * latest["volume"])
    latest["spread_pct"] = latest.get(
        "spread_pct", (latest["ask"] - latest["bid"]) / latest["close"] * 100
    )
    latest["relative_volume"] = latest.get("relative_volume", 1.0)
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

