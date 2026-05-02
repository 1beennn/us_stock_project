"""Risk management and position sizing rules."""

from __future__ import annotations

import math

import pandas as pd

from .config import (
    DEFAULT_ACCOUNT_EQUITY,
    MAX_POSITION_VALUE_PCT,
    MAX_SPREAD_PCT,
    MAX_STOP_LOSS_PCT,
    MIN_PRICE,
    OVERHEATED_GAP_PCT,
    RISK_PER_TRADE_PCT,
)


RISK_COLUMNS = [
    "position_size",
    "max_position_value",
    "risk_warning",
    "overheat_warning",
    "trade_allowed",
]


def calculate_position_size(
    entry_price: float,
    stop_loss: float,
    account_equity: float = DEFAULT_ACCOUNT_EQUITY,
    risk_per_trade_pct: float = RISK_PER_TRADE_PCT,
) -> int:
    """Calculate position size from allowed loss and risk per share."""
    try:
        entry_price = float(entry_price)
        stop_loss = float(stop_loss)
        account_equity = float(account_equity)
        risk_per_trade_pct = float(risk_per_trade_pct)
    except (TypeError, ValueError):
        return 0
    if (
        pd.isna(entry_price)
        or pd.isna(stop_loss)
        or pd.isna(account_equity)
        or pd.isna(risk_per_trade_pct)
        or entry_price <= 0
        or stop_loss <= 0
        or account_equity <= 0
        or risk_per_trade_pct <= 0
        or not math.isfinite(float(entry_price))
        or not math.isfinite(float(stop_loss))
        or not math.isfinite(float(account_equity))
        or not math.isfinite(float(risk_per_trade_pct))
    ):
        return 0
    risk_per_share = entry_price - stop_loss
    if pd.isna(risk_per_share) or risk_per_share <= 0 or not math.isfinite(float(risk_per_share)):
        return 0
    allowed_loss_amount = account_equity * risk_per_trade_pct
    return max(int(allowed_loss_amount // risk_per_share), 0)


def apply_risk_management(
    recommendations: pd.DataFrame,
    account_equity: float = DEFAULT_ACCOUNT_EQUITY,
    risk_per_trade_pct: float = RISK_PER_TRADE_PCT,
) -> pd.DataFrame:
    """Apply risk rules to candidate recommendations."""
    if recommendations.empty:
        return recommendations.copy()
    rows = []
    for _, row in recommendations.iterrows():
        enriched = row.to_dict()
        enriched.update(_risk_for_row(row, account_equity, risk_per_trade_pct))
        rows.append(enriched)
    return pd.DataFrame(rows)


def _risk_for_row(
    row: pd.Series,
    account_equity: float,
    risk_per_trade_pct: float,
) -> dict[str, object]:
    entry = float(row.get("entry_candidate_price", row.get("close", 0)) or 0)
    stop = float(row.get("recommended_stop_loss", 0) or 0)
    close = float(row.get("close", entry) or entry)
    risk_per_share = entry - stop
    warnings = []
    trade_allowed = True
    entry_status = str(row.get("entry_status", "avoid") or "avoid")
    overheat_warning = False

    total_score = float(row.get("total_score", row.get("score", 0)) or 0)
    if total_score < 60:
        warnings.append("score below 60")
        entry_status = "avoid"
        trade_allowed = False

    if close < MIN_PRICE:
        warnings.append("price below $5")
        trade_allowed = False
    if float(row.get("spread_pct", 999) or 999) > MAX_SPREAD_PCT:
        warnings.append("bid-ask spread above 0.5%")
        entry_status = "avoid"
        trade_allowed = False
    if float(row.get("pre_market_gap_pct", 0) or 0) >= OVERHEATED_GAP_PCT:
        warnings.append("overheated gap above 20%")
        overheat_warning = True
    if float(row.get("negative_news_count", 0) or 0) > 0 or float(row.get("risk_news_count", 0) or 0) > 0:
        warnings.append("negative or risk news present")
        entry_status = "avoid"
        trade_allowed = False
    if risk_per_share <= 0:
        warnings.append("invalid stop loss: risk per share is not positive")
        entry_status = "avoid"
        trade_allowed = False

    stop_loss_pct = float(row.get("stop_loss_pct", 0) or 0)
    if stop_loss_pct > MAX_STOP_LOSS_PCT:
        warnings.append("stop-loss width above configured limit")
        entry_status = "avoid"
        trade_allowed = False
    if float(row.get("risk_reward_ratio", 0) or 0) < 1.5:
        warnings.append("risk-reward ratio below 1.5R")
        if entry_status.lower() != "avoid":
            entry_status = "avoid" if total_score < 70 else "wait_for_pullback"
        trade_allowed = False
    if entry_status.lower() == "avoid":
        warnings.append("entry status is avoid")
        trade_allowed = False

    position_size = calculate_position_size(entry, stop, account_equity, risk_per_trade_pct)
    max_position_value = account_equity * MAX_POSITION_VALUE_PCT
    if position_size * entry > max_position_value and entry > 0:
        position_size = int(max_position_value // entry)
        warnings.append("position size capped by max position value")

    return {
        "entry_status": entry_status,
        "position_size": position_size,
        "max_position_value": round(max_position_value, 2),
        "risk_warning": "; ".join(warnings) if warnings else "none",
        "overheat_warning": overheat_warning,
        "trade_allowed": bool(trade_allowed and position_size > 0),
    }
