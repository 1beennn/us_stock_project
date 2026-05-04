"""Conditional entry price recommendation logic."""

from __future__ import annotations

import pandas as pd

from .config import MAX_SPREAD_PCT, MIN_RVOL
from .model_formulas import calculate_risk_reward_ratio


ENTRY_COLUMNS = [
    "entry_candidate_price",
    "entry_reason",
    "entry_signal_strength",
    "entry_status",
    "expected_risk_reward",
]


def recommend_entries(scored_candidates: pd.DataFrame) -> pd.DataFrame:
    """Recommend conditional entry prices instead of market orders."""
    if scored_candidates.empty:
        return scored_candidates.copy()

    rows = []
    for _, row in scored_candidates.iterrows():
        enriched = row.to_dict()
        recommendation = _recommend_entry_for_row(row)
        enriched.update(recommendation)
        rows.append(enriched)
    return pd.DataFrame(rows)


def _recommend_entry_for_row(row: pd.Series) -> dict[str, object]:
    close = float(row.get("close", 0) or 0)
    total_score = float(row.get("total_score", row.get("score", 0)) or 0)
    vwap = float(row.get("vwap", close) or close)
    ema9 = float(row.get("ema_9", close) or close)
    ema20 = float(row.get("ema_20", close) or close)
    rvol = float(row.get("relative_volume", 0) or 0)
    spread_pct = float(row.get("spread_pct", 999) or 999)
    news_score = float(row.get("news_score", 0) or 0)
    risk_news_count = float(row.get("risk_news_count", 0) or 0)
    prior_high = float(row.get("prior_high", close) or close)
    atr = max(float(row.get("atr", close * 0.01) or close * 0.01), close * 0.005)

    if total_score < 60:
        return {
            "entry_candidate_price": round(close, 2),
            "entry_reason": "score below 60, excluded by recommendation policy",
            "entry_signal_strength": "weak",
            "entry_status": "avoid",
            "expected_risk_reward": 0.0,
        }

    base_conditions = [
        close > vwap,
        ema9 > ema20,
        rvol >= MIN_RVOL,
        spread_pct <= MAX_SPREAD_PCT,
        news_score > 0,
        risk_news_count == 0,
    ]

    if not all(base_conditions):
        reason = _missing_entry_reason(row)
        return {
            "entry_candidate_price": round(close, 2),
            "entry_reason": reason,
            "entry_signal_strength": "weak",
            "entry_status": "avoid" if risk_news_count > 0 else "wait_for_pullback",
            "expected_risk_reward": 0.0,
        }

    if bool(row.get("high_breakout", False)):
        entry_price = max(close, prior_high * 1.001)
        reason = "High breakout entry candidate after prior high reclaim"
        status = "entry_possible"
        strength = "strong" if float(row.get("total_score", 0) or 0) >= 80 else "medium"
    elif close <= max(ema9, vwap) * 1.012:
        entry_price = close
        reason = "VWAP and 9EMA support bounce candidate"
        status = "entry_possible"
        strength = "medium"
    else:
        entry_price = max(vwap, ema9)
        reason = "Trend is constructive, but price is extended from VWAP/9EMA"
        status = "wait_for_pullback"
        strength = "medium"

    provisional_stop = max(min(vwap * 0.995, entry_price - atr * 0.5), entry_price - atr * 1.25)
    risk = max(entry_price - provisional_stop, 0.01)
    expected_target = entry_price + max(atr * 2, entry_price * 0.035)
    expected_rr = calculate_risk_reward_ratio(expected_target - entry_price, risk)
    if expected_rr < 1.5:
        status = "avoid" if total_score < 70 else "wait_for_pullback"
        strength = "weak"
        reason = f"{reason}; expected risk-reward below 1.5R"

    return {
        "entry_candidate_price": round(entry_price, 2),
        "entry_reason": reason,
        "entry_signal_strength": strength,
        "entry_status": status,
        "expected_risk_reward": round(expected_rr, 2),
    }


def _missing_entry_reason(row: pd.Series) -> str:
    """Explain why entry is not ready."""
    reasons = []
    close = float(row.get("close", 0) or 0)
    if close <= float(row.get("vwap", close + 1) or close + 1):
        reasons.append("price below VWAP")
    if float(row.get("ema_9", 0) or 0) <= float(row.get("ema_20", 0) or 0):
        reasons.append("9EMA not above 20EMA")
    if float(row.get("relative_volume", 0) or 0) < MIN_RVOL:
        reasons.append("RVOL below 2.0")
    if float(row.get("spread_pct", 999) or 999) > MAX_SPREAD_PCT:
        reasons.append("spread above 0.5%")
    if float(row.get("news_score", 0) or 0) <= 0:
        reasons.append("no positive material score")
    if float(row.get("risk_news_count", 0) or 0) > 0:
        reasons.append("risk news present")
    return "; ".join(reasons) if reasons else "conditions not aligned"
