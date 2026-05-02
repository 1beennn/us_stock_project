"""Tests for output CSV validation."""

from __future__ import annotations

import pandas as pd

from src.output_validator import validate_scored_candidates


def test_validate_scored_candidates_warns_on_bad_prices() -> None:
    """Validator should report inconsistent trade plan values."""
    df = pd.DataFrame(
        [
            {
                "symbol": "BAD",
                "close": -1,
                "spread_pct": 6,
                "pre_market_gap_pct": 25,
                "total_score": 70,
                "grade": "B",
                "entry_candidate_price": 10,
                "entry_status": "entry_possible",
                "recommended_stop_loss": 11,
                "risk_per_share": -1,
                "take_profit_1": 9,
                "take_profit_2": 8,
                "risk_reward_ratio": -1,
                "risk_warning": "none",
                "trade_allowed": True,
            }
        ]
    )
    warnings = validate_scored_candidates(df)
    assert any("stop loss is not below entry" in warning for warning in warnings)
    assert any("take_profit_1 is not above entry" in warning for warning in warnings)
    assert any("spread_pct has abnormal values" in warning for warning in warnings)
