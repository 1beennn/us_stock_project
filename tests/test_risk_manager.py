"""Tests for risk manager."""

from __future__ import annotations

import pandas as pd

from src.risk_manager import apply_risk_management, calculate_position_size


def test_calculate_position_size_uses_allowed_loss() -> None:
    """Position size should be account risk divided by per-share risk."""
    assert calculate_position_size(100, 95, account_equity=10_000, risk_per_trade_pct=0.01) == 20


def test_calculate_position_size_handles_invalid_risk() -> None:
    """Invalid or zero risk inputs should return 0 rather than raising."""
    assert calculate_position_size(100, 100, account_equity=10_000, risk_per_trade_pct=0.01) == 0
    assert calculate_position_size(100, 101, account_equity=10_000, risk_per_trade_pct=0.01) == 0
    assert calculate_position_size(float("inf"), 95, account_equity=10_000, risk_per_trade_pct=0.01) == 0


def test_apply_risk_management_blocks_wide_spread() -> None:
    """Wide spreads should block a trade."""
    df = pd.DataFrame(
        [
            {
                "symbol": "TEST",
                "close": 20,
                "entry_candidate_price": 20,
                "recommended_stop_loss": 19,
                "stop_loss_pct": 5,
                "spread_pct": 0.8,
                "pre_market_gap_pct": 3,
                "risk_news_count": 0,
                "risk_reward_ratio": 2,
                "entry_status": "entry_possible",
            }
        ]
    )
    result = apply_risk_management(df)
    assert bool(result.loc[0, "trade_allowed"]) is False


def test_apply_risk_management_avoids_low_score() -> None:
    """Scores below 60 should force entry_status to avoid."""
    df = pd.DataFrame(
        [
            {
                "symbol": "TEST",
                "close": 20,
                "entry_candidate_price": 20,
                "recommended_stop_loss": 19,
                "stop_loss_pct": 5,
                "spread_pct": 0.2,
                "pre_market_gap_pct": 3,
                "negative_news_count": 0,
                "risk_news_count": 0,
                "risk_reward_ratio": 2,
                "entry_status": "entry_possible",
                "total_score": 59,
            }
        ]
    )
    result = apply_risk_management(df)
    assert result.loc[0, "entry_status"] == "avoid"
