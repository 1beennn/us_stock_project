"""Tests for entry, exit, and add-position recommenders."""

from __future__ import annotations

import pandas as pd

from src.add_position_recommender import recommend_add_positions
from src.entry_recommender import recommend_entries
from src.exit_recommender import add_exit_recommendations


def test_entry_and_exit_recommendations_create_prices() -> None:
    """Entry and exit recommendation columns should be generated."""
    scored = pd.DataFrame(
        [
            {
                "symbol": "TEST",
                "close": 20,
                "high": 20.4,
                "low": 19.5,
                "prior_high": 19.8,
                "rolling_swing_low": 19,
                "vwap": 19.5,
                "ema_9": 20,
                "ema_20": 19,
                "relative_volume": 3,
                "spread_pct": 0.2,
                "news_score": 5,
                "risk_news_count": 0,
                "high_breakout": True,
                "atr": 0.8,
                "total_score": 82,
            }
        ]
    )
    entries = recommend_entries(scored)
    result = add_exit_recommendations(entries)
    assert result.loc[0, "entry_candidate_price"] > result.loc[0, "recommended_stop_loss"]
    assert result.loc[0, "take_profit_1"] > result.loc[0, "entry_candidate_price"]
    assert result.loc[0, "take_profit_2"] > result.loc[0, "entry_candidate_price"]
    assert result.loc[0, "risk_reward_ratio"] >= 1.5


def test_low_score_candidate_is_avoid() -> None:
    """A candidate below 60 points should not receive an actionable entry status."""
    scored = pd.DataFrame(
        [
            {
                "symbol": "TEST",
                "close": 20,
                "vwap": 19,
                "ema_9": 20,
                "ema_20": 19,
                "relative_volume": 3,
                "spread_pct": 0.2,
                "news_score": 5,
                "risk_news_count": 0,
                "atr": 0.8,
                "total_score": 59,
            }
        ]
    )
    result = recommend_entries(scored)
    assert result.loc[0, "entry_status"] == "avoid"


def test_add_position_never_averages_down() -> None:
    """A losing position should not receive an add-position recommendation."""
    positions = pd.DataFrame(
        [
            {
                "symbol": "TEST",
                "entry_price": 20,
                "current_price": 18,
                "quantity": 10,
                "stop_loss": 17,
                "take_profit_1": 22,
                "take_profit_2": 24,
                "entry_time": "2026-01-01",
                "position_status": "open",
            }
        ]
    )
    market = pd.DataFrame(
        [
            {
                "symbol": "TEST",
                "close": 18,
                "vwap": 18.5,
                "ema_9": 18,
                "ema_20": 18.2,
                "relative_volume": 3,
                "spread_pct": 0.2,
            }
        ]
    )
    result = recommend_add_positions(positions, market)
    assert result.loc[0, "add_position_status"] == "no_add_position"
