"""Universe screening for all analyzed stocks."""

from __future__ import annotations

import pandas as pd

from .config import (
    ALL_SCREENED_STOCKS_PATH,
    MAX_SPREAD_PCT,
    MIN_DOLLAR_VOLUME,
    MIN_PRE_MARKET_GAP_PCT,
    MIN_PRICE,
    MIN_RVOL,
)
from .model_formulas import calculate_dollar_volume, calculate_rvol, calculate_spread_pct
from .utils import latest_rows_by_symbol


UNIVERSE_SCREEN_COLUMNS = [
    "symbol",
    "sector",
    "close",
    "dollar_volume",
    "rvol",
    "spread_pct",
    "pre_market_gap_pct",
    "passed_filter",
    "exclude_reason",
    "score",
    "grade",
    "risk_warning",
    "entry_status",
]


def screen_universe(
    price_data: pd.DataFrame,
    recommendations: pd.DataFrame | None = None,
    output_path=ALL_SCREENED_STOCKS_PATH,
) -> pd.DataFrame:
    """Screen every latest symbol row and persist the full universe result."""
    screened = build_universe_screen(price_data, recommendations)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    screened.to_csv(output_path, index=False)
    return screened


def build_universe_screen(
    price_data: pd.DataFrame,
    recommendations: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Return pass/fail screening rows for all symbols in the price sample."""
    if price_data.empty:
        return pd.DataFrame(columns=UNIVERSE_SCREEN_COLUMNS)

    latest = latest_rows_by_symbol(price_data).copy()
    recommendation_map = _recommendation_map(recommendations)
    rows = []

    for _, row in latest.iterrows():
        symbol = str(row.get("symbol", ""))
        close = row.get("close", 0)
        volume = row.get("volume", 0)
        average_volume = row.get("avg_volume", 0)
        bid = row.get("bid", 0)
        ask = row.get("ask", 0)
        dollar_volume = row.get("dollar_volume", calculate_dollar_volume(close, volume))
        spread_pct = row.get("spread_pct", calculate_spread_pct(bid, ask, close))
        rvol = row.get("relative_volume", calculate_rvol(volume, average_volume))
        passed_filter, exclude_reason = _screening_result(row, dollar_volume, rvol, spread_pct)
        recommendation = recommendation_map.get(symbol, {})
        risk_warning = recommendation.get("risk_warning") or _risk_warning_for_exclusion(exclude_reason)
        entry_status = recommendation.get("entry_status") or ("entry_possible" if passed_filter else "avoid")

        rows.append(
            {
                "symbol": symbol,
                "sector": row.get("sector", ""),
                "close": _round_float(close),
                "dollar_volume": _round_float(dollar_volume),
                "rvol": _round_float(rvol),
                "spread_pct": _round_float(spread_pct),
                "pre_market_gap_pct": _round_float(row.get("pre_market_gap_pct", 0)),
                "passed_filter": bool(passed_filter),
                "exclude_reason": exclude_reason,
                "score": _round_float(recommendation.get("score", 0)),
                "grade": recommendation.get("grade", "D"),
                "risk_warning": risk_warning if risk_warning else "none",
                "entry_status": entry_status,
            }
        )

    return pd.DataFrame(rows, columns=UNIVERSE_SCREEN_COLUMNS).sort_values(
        ["passed_filter", "score", "symbol"],
        ascending=[False, False, True],
    ).reset_index(drop=True)


def _screening_result(row: pd.Series, dollar_volume: object, rvol: object, spread_pct: object) -> tuple[bool, str]:
    """Apply the same basic filter and return pass flag plus reasons."""
    checks = {
        "price_below_5": float(row.get("close", 0) or 0) < MIN_PRICE,
        "dollar_volume_below_50m": float(dollar_volume or 0) < MIN_DOLLAR_VOLUME,
        "rvol_below_2": float(rvol or 0) < MIN_RVOL,
        "spread_above_0_5pct": float(spread_pct or 999) > MAX_SPREAD_PCT,
        "no_gap_or_breakout": (
            float(row.get("pre_market_gap_pct", 0) or 0) < MIN_PRE_MARKET_GAP_PCT
            and not bool(row.get("high_breakout", False))
        ),
    }
    failed = [reason for reason, failed in checks.items() if failed]
    if not failed:
        return True, ""
    return False, "; ".join(failed)


def _recommendation_map(recommendations: pd.DataFrame | None) -> dict[str, dict[str, object]]:
    """Index scored recommendation rows by symbol."""
    if recommendations is None or recommendations.empty or "symbol" not in recommendations.columns:
        return {}
    result = {}
    for _, row in recommendations.iterrows():
        symbol = str(row.get("symbol", ""))
        result[symbol] = row.to_dict()
    return result


def _risk_warning_for_exclusion(exclude_reason: str) -> str:
    """Map screening exclusion reasons that are direct risk controls to warnings."""
    reasons = {reason.strip() for reason in str(exclude_reason or "").split(";") if reason.strip()}
    warnings = []
    if "price_below_5" in reasons:
        warnings.append("price below $5")
    if "spread_above_0_5pct" in reasons:
        warnings.append("bid-ask spread above 0.5%")
    return "; ".join(warnings) if warnings else "none"


def _round_float(value: object) -> float:
    """Round finite numeric values for stable CSV output."""
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return 0.0
    if pd.isna(numeric):
        return 0.0
    return round(numeric, 4)
