"""Tests for technical indicators."""

from __future__ import annotations

import pandas as pd

from src.indicators import add_all_indicators


def _sample_prices() -> pd.DataFrame:
    rows = []
    for i in range(25):
        close = 10 + i * 0.2
        rows.append(
            {
                "symbol": "TEST",
                "datetime": f"2026-01-01 09:{30 + i:02d}:00",
                "open": close - 0.1,
                "high": close + 0.2,
                "low": close - 0.2,
                "close": close,
                "volume": 1000 + i * 100,
                "pre_market_volume": 500,
                "pre_market_gap_pct": 4.0,
                "bid": close - 0.01,
                "ask": close + 0.01,
                "sector": "Test",
            }
        )
    return pd.DataFrame(rows)


def test_add_all_indicators_adds_required_columns() -> None:
    """All required indicator columns should be created."""
    result = add_all_indicators(_sample_prices())
    for column in [
        "sma_20",
        "ema_9",
        "vwap",
        "rsi",
        "macd",
        "stoch_k",
        "atr",
        "volume_change_rate",
        "relative_volume",
        "high_breakout",
    ]:
        assert column in result.columns
    assert not result["vwap"].isna().all()

