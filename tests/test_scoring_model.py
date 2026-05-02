"""Tests for scoring model."""

from __future__ import annotations

import pandas as pd

from src.scoring_model import score_candidates


def test_score_candidates_generates_grade_and_score() -> None:
    """Scoring should return a numeric score and a grade."""
    candidates = pd.DataFrame(
        [
            {
                "symbol": "TEST",
                "close": 20,
                "dollar_volume": 100_000_000,
                "relative_volume": 3.0,
                "high_breakout": True,
                "pre_market_gap_pct": 4,
                "close_position_in_range": 0.9,
                "vwap": 19,
                "ema_9": 20,
                "ema_20": 19,
                "sma_20": 18,
                "sma_50": 17,
                "sma_200": 16,
                "rsi": 60,
                "macd_hist": 1,
                "stoch_bullish_cross": True,
                "bullish_candle": True,
                "close_near_high": True,
                "spread_pct": 0.2,
            }
        ]
    )
    news = pd.DataFrame(
        [
            {
                "symbol": "TEST",
                "positive_news_count": 1,
                "negative_news_count": 0,
                "risk_news_count": 0,
                "news_material_score": 5,
                "main_news_headline": "Test wins contract",
                "risk_news_headline": "",
            }
        ]
    )
    result = score_candidates(candidates, news)
    assert result.loc[0, "total_score"] > 0
    assert result.loc[0, "grade"] in {"A", "B", "C", "D"}

