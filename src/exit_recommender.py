"""Stop-loss and take-profit recommendation logic."""

from __future__ import annotations

import math

import pandas as pd


EXIT_COLUMNS = [
    "recommended_stop_loss",
    "stop_loss_reason",
    "risk_per_share",
    "stop_loss_pct",
    "take_profit_1",
    "take_profit_2",
    "resistance_take_profit",
    "take_profit_reason",
    "risk_reward_ratio",
    "exit_plan_summary",
]


def recommend_stop_losses(entries: pd.DataFrame) -> pd.DataFrame:
    """Recommend stop-loss levels based on VWAP, swing low, and ATR."""
    if entries.empty:
        return entries.copy()
    rows = []
    for _, row in entries.iterrows():
        enriched = row.to_dict()
        enriched.update(_stop_loss_for_row(row))
        rows.append(enriched)
    return pd.DataFrame(rows)


def recommend_take_profits(entries_with_stops: pd.DataFrame) -> pd.DataFrame:
    """Recommend 1R and 2R take-profit levels."""
    if entries_with_stops.empty:
        return entries_with_stops.copy()
    rows = []
    for _, row in entries_with_stops.iterrows():
        enriched = row.to_dict()
        enriched.update(_take_profit_for_row(row))
        rows.append(enriched)
    return pd.DataFrame(rows)


def add_exit_recommendations(entries: pd.DataFrame) -> pd.DataFrame:
    """Add both stop-loss and take-profit recommendations."""
    return recommend_take_profits(recommend_stop_losses(entries))


def _stop_loss_for_row(row: pd.Series) -> dict[str, object]:
    entry = float(row.get("entry_candidate_price", row.get("close", 0)) or 0)
    close = float(row.get("close", entry) or entry)
    vwap = float(row.get("vwap", close) or close)
    prior_high = float(row.get("prior_high", close) or close)
    swing_low = float(row.get("rolling_swing_low", row.get("low", close)) or row.get("low", close))
    atr = max(float(row.get("atr", close * 0.01) or close * 0.01), close * 0.005)

    vwap_stop = vwap * 0.995
    swing_low_stop = swing_low * 0.995
    breakout_stop = prior_high * 0.995
    atr_stop = entry - 0.75 * atr

    valid_stops = [
        value for value in [vwap_stop, swing_low_stop, breakout_stop, atr_stop] if _is_valid_stop(value, entry)
    ]
    if not valid_stops:
        stop = entry - atr
        reason = "ATR fallback stop because logical stops were above entry"
    elif "breakout" in str(row.get("entry_reason", "")).lower():
        breakout_stops = [
            value for value in [breakout_stop, swing_low_stop, atr_stop] if _is_valid_stop(value, entry)
        ]
        stop = max(breakout_stops or valid_stops)
        reason = "Breakout logic stop near prior high/swing low with ATR check"
    elif "vwap" in str(row.get("entry_reason", "")).lower():
        vwap_stops = [value for value in [vwap_stop, atr_stop] if _is_valid_stop(value, entry)]
        stop = max(vwap_stops or valid_stops)
        reason = "VWAP support entry stop below VWAP with ATR check"
    else:
        stop = max(valid_stops)
        reason = "Nearest logical stop below entry"

    min_tick = max(0.01, entry * 0.0005)
    if entry > 0:
        stop = max(min(stop, entry - min_tick), min_tick)
    risk_per_share = max(entry - stop, 0.01)
    stop_loss_pct = risk_per_share / entry * 100 if entry > 0 else 0
    if stop_loss_pct > 7:
        reason = f"{reason}; stop width is high, consider avoiding entry"

    return {
        "recommended_stop_loss": round(stop, 2),
        "stop_loss_reason": reason,
        "risk_per_share": round(risk_per_share, 2),
        "stop_loss_pct": round(stop_loss_pct, 2),
    }


def _take_profit_for_row(row: pd.Series) -> dict[str, object]:
    entry = float(row.get("entry_candidate_price", row.get("close", 0)) or 0)
    stop = float(row.get("recommended_stop_loss", 0) or 0)
    prior_high = float(row.get("prior_high", 0) or 0)
    current_high = float(row.get("high", 0) or 0)
    risk = max(entry - stop, 0.01)
    take_profit_1 = entry + risk
    take_profit_2 = entry + risk * 2
    if take_profit_1 <= entry:
        take_profit_1 = entry + 0.01
    if take_profit_2 <= entry:
        take_profit_2 = take_profit_1 + 0.01
    resistance_take_profit = max(prior_high, current_high)
    reward = take_profit_2 - entry
    risk_reward_ratio = reward / risk if risk > 0 else 0.0

    summary = (
        "Take partial profit near 1R, reduce more or trail stop near 2R, "
        "and warn on VWAP/9EMA loss."
    )
    return {
        "take_profit_1": round(take_profit_1, 2),
        "take_profit_2": round(take_profit_2, 2),
        "resistance_take_profit": round(resistance_take_profit, 2),
        "take_profit_reason": "1R/2R staged profit plan with resistance reference",
        "risk_reward_ratio": round(risk_reward_ratio, 2),
        "exit_plan_summary": summary,
    }


def _is_valid_stop(value: float, entry: float) -> bool:
    """Return True when a stop candidate is finite, positive, and below entry."""
    return value > 0 and value < entry and math.isfinite(value)
