"""Tests for mathematical model formula helpers."""

from __future__ import annotations

from src.model_formulas import (
    calculate_conservative_kelly,
    calculate_expectancy,
    calculate_profit_factor,
    calculate_risk_reward_ratio,
    calculate_rvol,
    calculate_spread_pct,
)


def test_zero_division_cases_return_safe_values() -> None:
    """Formula helpers should not raise or return invalid values on zero denominators."""
    assert calculate_spread_pct(10, 11, 0) == 0.0
    assert calculate_rvol(100, 0) == 0.0
    assert calculate_risk_reward_ratio(10, 0) == 0.0
    assert calculate_profit_factor(100, 0) == 0.0


def test_risk_reward_ratio() -> None:
    """Risk-reward ratio is expected reward divided by expected risk."""
    assert calculate_risk_reward_ratio(6, 3) == 2.0


def test_expectancy() -> None:
    """Expectancy combines weighted average win and weighted average loss."""
    assert calculate_expectancy(0.5, 4, 2) == 1.0


def test_profit_factor() -> None:
    """Profit factor uses gross profit over absolute gross loss."""
    assert calculate_profit_factor(300, -100) == 3.0


def test_conservative_kelly_clips_negative_to_zero() -> None:
    """A negative Kelly result should be clipped to zero."""
    assert calculate_conservative_kelly(0.3, 1.0) == 0.0
