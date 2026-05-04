"""Tests for strategy model comparison."""

from __future__ import annotations

import pandas as pd

from src.strategy_models import MomentumBreakoutModel, add_best_strategy_model


def _candidate_row() -> pd.Series:
    return pd.Series(
        {
            "symbol": "TEST",
            "close": 105,
            "open": 102,
            "vwap": 101,
            "ema_9": 104,
            "ema_20": 100,
            "relative_volume": 2.5,
            "prior_high": 103,
            "high_breakout": True,
            "close_near_high": True,
            "pre_market_gap_pct": 4,
            "spread_pct": 0.2,
            "positive_news_count": 1,
            "news_material_score": 4,
            "risk_news_count": 0,
            "sector": "Technology",
        }
    )


def test_strategy_model_returns_model_score() -> None:
    """Each strategy model should return a normalized model score."""
    result = MomentumBreakoutModel().evaluate(_candidate_row())
    assert result.model_name == "Momentum Breakout Model"
    assert result.model_score > 0
    assert result.model_signal in {"strong_candidate", "watch_candidate", "weak_candidate", "avoid"}


def test_add_best_strategy_model_adds_best_model_columns() -> None:
    """Best strategy selection should add the required columns."""
    result = add_best_strategy_model(pd.DataFrame([_candidate_row().to_dict()]))
    for column in ["best_model", "model_score", "model_signal", "model_reason"]:
        assert column in result.columns
    assert result.loc[0, "model_score"] > 0
