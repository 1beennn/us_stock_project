"""Current position management utilities."""

from __future__ import annotations

import pandas as pd

from .add_position_recommender import recommend_add_positions
from .utils import latest_rows_by_symbol


POSITION_MANAGER_COLUMNS = [
    "symbol",
    "entry_price",
    "current_price",
    "quantity",
    "unrealized_return_pct",
    "first_take_profit_reached",
    "breakeven_stop_recommended",
    "exit_warning",
    "position_status_recommendation",
]


def manage_positions(
    positions: pd.DataFrame,
    enriched_price_data: pd.DataFrame,
    news_features: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Evaluate open positions and connect add-position logic."""
    if positions.empty:
        return positions.copy()

    latest = latest_rows_by_symbol(enriched_price_data)
    add_recommendations = recommend_add_positions(positions, latest, news_features)

    rows = []
    for _, row in add_recommendations.iterrows():
        enriched = row.to_dict()
        current_price = float(row.get("current_price", row.get("close", 0)) or row.get("close", 0) or 0)
        entry_price = float(row.get("entry_price", 0) or 0)
        take_profit_1 = float(row.get("take_profit_1", 0) or 0)
        vwap = float(row.get("vwap", current_price) or current_price)
        ema9 = float(row.get("ema_9", current_price) or current_price)
        swing_low = float(row.get("rolling_swing_low", row.get("low", current_price)) or current_price)

        return_pct = ((current_price - entry_price) / entry_price * 100) if entry_price > 0 else 0
        first_tp = take_profit_1 > 0 and current_price >= take_profit_1
        breakeven = first_tp and str(row.get("position_status", "")) != "closed"

        warnings = []
        if current_price < ema9:
            warnings.append("9EMA lost")
        if current_price < vwap:
            warnings.append("VWAP lost")
        if current_price < swing_low:
            warnings.append("previous swing low lost")
        if float(row.get("risk_news_count", 0) or 0) > 0:
            warnings.append("risk news present")

        if warnings:
            recommendation = "exit_warning"
        elif str(row.get("add_position_status", "")) == "add_position_possible":
            recommendation = "add_position_possible"
        elif breakeven:
            recommendation = "breakeven_stop_set"
        else:
            recommendation = str(row.get("position_status", "open"))

        enriched["current_price"] = round(current_price, 2)
        enriched["unrealized_return_pct"] = round(return_pct, 2)
        enriched["first_take_profit_reached"] = bool(first_tp)
        enriched["breakeven_stop_recommended"] = bool(breakeven)
        enriched["exit_warning"] = "; ".join(warnings) if warnings else "none"
        enriched["position_status_recommendation"] = recommendation
        rows.append(enriched)

    return pd.DataFrame(rows)
