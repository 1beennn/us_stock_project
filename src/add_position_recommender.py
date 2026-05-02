"""Add-position and exposure adjustment logic."""

from __future__ import annotations

import pandas as pd

from .config import DEFAULT_ACCOUNT_EQUITY, MAX_SPREAD_PCT, RISK_PER_TRADE_PCT


ADD_POSITION_COLUMNS = [
    "add_position_score",
    "add_position_status",
    "recommended_add_size_pct",
    "add_position_reason",
    "new_average_price_estimate",
    "risk_after_add_position",
]


def recommend_add_positions(
    positions: pd.DataFrame,
    latest_market_data: pd.DataFrame,
    news_features: pd.DataFrame | None = None,
    account_equity: float = DEFAULT_ACCOUNT_EQUITY,
) -> pd.DataFrame:
    """Recommend add-position decisions for existing open positions.

    손실 구간 물타기는 금지하고, 수익 중인 포지션의 제한적 피라미딩만 검토한다.
    """
    if positions.empty:
        return positions.copy()

    market_cols = [
        "symbol",
        "close",
        "vwap",
        "ema_9",
        "ema_20",
        "rsi",
        "macd_hist",
        "relative_volume",
        "spread_pct",
        "rolling_swing_low",
        "low",
    ]
    available_cols = [col for col in market_cols if col in latest_market_data.columns]
    market = latest_market_data[available_cols].copy() if not latest_market_data.empty else pd.DataFrame()
    df = positions.merge(market, on="symbol", how="left", suffixes=("", "_market"))

    if news_features is not None and not news_features.empty:
        df = df.merge(news_features[["symbol", "risk_news_count", "risk_news_headline"]], on="symbol", how="left")
    else:
        df["risk_news_count"] = 0
        df["risk_news_headline"] = ""

    df["risk_news_count"] = pd.to_numeric(df["risk_news_count"], errors="coerce").fillna(0)
    df["risk_news_headline"] = df["risk_news_headline"].fillna("")

    rows = []
    for _, row in df.iterrows():
        enriched = row.to_dict()
        enriched.update(_add_position_for_row(row, account_equity))
        rows.append(enriched)
    return pd.DataFrame(rows)


def _add_position_for_row(row: pd.Series, account_equity: float) -> dict[str, object]:
    entry_price = float(row.get("entry_price", 0) or 0)
    current_price = float(row.get("current_price", row.get("close", 0)) or row.get("close", 0) or 0)
    quantity = float(row.get("quantity", 0) or 0)
    stop_loss = float(row.get("stop_loss", 0) or 0)
    vwap = float(row.get("vwap", current_price) or current_price)
    ema9 = float(row.get("ema_9", current_price) or current_price)
    ema20 = float(row.get("ema_20", current_price) or current_price)
    rvol = float(row.get("relative_volume", 1) or 1)
    spread_pct = float(row.get("spread_pct", 999) or 999)
    risk_news_count = float(row.get("risk_news_count", 0) or 0)

    blocking_reasons = []
    if current_price <= entry_price:
        blocking_reasons.append("loss averaging is prohibited: current price is not above average cost")
    if current_price <= vwap:
        blocking_reasons.append("price below VWAP")
    if ema9 <= ema20:
        blocking_reasons.append("9EMA not above 20EMA")
    if spread_pct > MAX_SPREAD_PCT:
        blocking_reasons.append("spread expanded above 0.5%")
    if risk_news_count > 0:
        blocking_reasons.append("risk news present")
    if stop_loss > 0 and current_price <= stop_loss * 1.015:
        blocking_reasons.append("price is too close to stop loss")

    if blocking_reasons:
        return {
            "add_position_score": 0,
            "add_position_status": "no_add_position",
            "recommended_add_size_pct": 0.0,
            "add_position_reason": "; ".join(blocking_reasons),
            "new_average_price_estimate": round(entry_price, 2),
            "risk_after_add_position": _risk_amount(entry_price, stop_loss, quantity),
        }

    score = 0.0
    if current_price > entry_price:
        score += 20
    if current_price > vwap:
        score += 20
    if ema9 > ema20:
        score += 15
    if float(row.get("rsi", 0) or 0) >= 50 or float(row.get("macd_hist", 0) or 0) > 0:
        score += 15
    if rvol >= 2:
        score += 10

    add_size_pct = 0.25
    add_quantity = max(quantity * add_size_pct, 0)
    new_avg = _new_average_price(entry_price, current_price, quantity, add_quantity)
    risk_after_add = _risk_amount(new_avg, stop_loss, quantity + add_quantity)
    allowed_loss = account_equity * RISK_PER_TRADE_PCT
    if risk_after_add <= allowed_loss:
        score += 20
    else:
        blocking_reasons.append("risk after add exceeds allowed per-trade loss")

    if score >= 80 and not blocking_reasons:
        status = "add_position_possible"
        recommended_pct = 0.25
    elif score >= 65:
        status = "small_add_position_only"
        recommended_pct = 0.15
    else:
        status = "no_add_position"
        recommended_pct = 0.0

    if blocking_reasons:
        status = "no_add_position"
        recommended_pct = 0.0

    reason = (
        "profitable position, above VWAP, trend aligned, risk within limit"
        if not blocking_reasons
        else "; ".join(blocking_reasons)
    )
    return {
        "add_position_score": round(score, 2),
        "add_position_status": status,
        "recommended_add_size_pct": recommended_pct,
        "add_position_reason": reason,
        "new_average_price_estimate": round(new_avg, 2),
        "risk_after_add_position": round(risk_after_add, 2),
    }


def _new_average_price(
    entry_price: float,
    add_price: float,
    quantity: float,
    add_quantity: float,
) -> float:
    """Estimate new average price after an add."""
    total_quantity = quantity + add_quantity
    if total_quantity <= 0:
        return entry_price
    return ((entry_price * quantity) + (add_price * add_quantity)) / total_quantity


def _risk_amount(avg_price: float, stop_loss: float, quantity: float) -> float:
    """Calculate dollar risk to stop for a position."""
    if stop_loss <= 0 or avg_price <= stop_loss:
        return 0.0
    return max((avg_price - stop_loss) * quantity, 0)
