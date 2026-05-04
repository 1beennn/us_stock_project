"""Tests for model performance analyzer."""

from __future__ import annotations

import pandas as pd

from src.performance_analyzer import analyze_model_performance, summarize_model_performance


def test_performance_analyzer_handles_zero_trade_input() -> None:
    """Empty trade input should produce safe metrics for all models."""
    result = summarize_model_performance(pd.DataFrame())
    assert not result.empty
    assert (result["total_trades"] == 0).all()
    assert result["profit_factor"].notna().all()
    assert result["pass_fail_status"].eq("insufficient_sample").all()


def test_analyze_model_performance_can_write_csv(tmp_path) -> None:
    """Analyzer should write model_performance_summary-style CSV output."""
    price_data = pd.DataFrame(
        [
            {"symbol": "TEST", "datetime": "2026-01-01 09:30", "close": 100, "high": 101, "low": 99},
            {"symbol": "TEST", "datetime": "2026-01-01 10:00", "close": 103, "high": 104, "low": 102},
        ]
    )
    recommendations = pd.DataFrame(
        [
            {
                "symbol": "TEST",
                "entry_status": "entry_possible",
                "entry_candidate_price": 100,
                "recommended_stop_loss": 98,
                "take_profit_1": 102,
                "take_profit_2": 104,
                "best_model": "Momentum Breakout Model",
            }
        ]
    )
    output_path = tmp_path / "model_performance_summary.csv"
    result = analyze_model_performance(price_data, recommendations, output_path)
    assert output_path.exists()
    assert "model_name" in result.columns
    assert "profit_factor" in result.columns
