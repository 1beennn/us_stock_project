"""Mathematical formulas used by screening and profitability exploration.

These helpers are intentionally side-effect free. They do not place orders,
connect to brokers, or recommend automated trading actions.
"""

from __future__ import annotations

import math
from collections.abc import Iterable


def calculate_dollar_volume(close: object, volume: object) -> float:
    """Return traded dollar value as close * volume."""
    return _finite_or_default(_to_float(close) * _to_float(volume))


def calculate_spread_pct(bid: object, ask: object, close: object) -> float:
    """Return bid-ask spread as a percentage of close."""
    close_value = _to_float(close)
    if close_value <= 0:
        return 0.0
    return _finite_or_default(((_to_float(ask) - _to_float(bid)) / close_value) * 100)


def calculate_rvol(current_volume: object, average_volume: object) -> float:
    """Return relative volume versus a recent average."""
    average = _to_float(average_volume)
    if average <= 0:
        return 0.0
    return _finite_or_default(_to_float(current_volume) / average)


def calculate_vwap(price: object, volume: object) -> float:
    """Return volume-weighted average price for scalar or iterable inputs."""
    prices = _as_float_list(price)
    volumes = _as_float_list(volume)
    if not prices or not volumes:
        return 0.0
    if len(prices) != len(volumes):
        if len(prices) == 1:
            prices = prices * len(volumes)
        elif len(volumes) == 1:
            volumes = volumes * len(prices)
        else:
            return 0.0
    total_volume = sum(volumes)
    if total_volume <= 0:
        return 0.0
    return _finite_or_default(sum(p * v for p, v in zip(prices, volumes)) / total_volume)


def calculate_risk_reward_ratio(expected_reward: object, expected_risk: object) -> float:
    """Return reward divided by risk."""
    risk = _to_float(expected_risk)
    if risk <= 0:
        return 0.0
    return _finite_or_default(_to_float(expected_reward) / risk)


def calculate_expectancy(win_rate: object, average_win: object, average_loss: object) -> float:
    """Return expectancy using win_rate * avg_win - loss_rate * abs(avg_loss)."""
    win_rate_value = _normalize_rate(win_rate)
    loss_rate = 1 - win_rate_value
    expectancy = win_rate_value * _to_float(average_win) - loss_rate * abs(_to_float(average_loss))
    return _finite_or_default(expectancy)


def calculate_profit_factor(gross_profit: object, gross_loss: object) -> float:
    """Return gross profit divided by absolute gross loss."""
    loss = abs(_to_float(gross_loss))
    if loss <= 0:
        return 0.0
    return _finite_or_default(_to_float(gross_profit) / loss)


def calculate_r_multiple(trade_return: object, initial_risk: object) -> float:
    """Return trade result in units of initial risk."""
    risk = abs(_to_float(initial_risk))
    if risk <= 0:
        return 0.0
    return _finite_or_default(_to_float(trade_return) / risk)


def calculate_conservative_kelly(win_rate: object, reward_risk_ratio: object) -> float:
    """Return a half-Kelly reference metric, clipped at zero.

    This is a research/reference indicator only. It is not an investment
    allocation recommendation and must not be used for automated position sizing.
    """
    win_rate_value = _normalize_rate(win_rate)
    ratio = _to_float(reward_risk_ratio)
    if ratio <= 0:
        return 0.0
    raw_kelly = win_rate_value - ((1 - win_rate_value) / ratio)
    return _finite_or_default(max(raw_kelly * 0.5, 0.0))


def calculate_volatility_adjusted_score(
    raw_score: object,
    atr_pct: object,
    minimum_volatility_floor: float = 0.01,
) -> float:
    """Reduce raw score when volatility is high, while avoiding division by zero."""
    raw = _to_float(raw_score)
    floor = max(_to_float(minimum_volatility_floor), 0.0001)
    volatility = max(abs(_to_float(atr_pct)), floor)
    adjusted = raw / (1 + volatility)
    return _finite_or_default(adjusted)


def _normalize_rate(value: object) -> float:
    """Accept win rates as either 0-1 ratios or 0-100 percentages."""
    rate = _to_float(value)
    if rate > 1:
        rate /= 100
    return min(max(rate, 0.0), 1.0)


def _to_float(value: object) -> float:
    """Convert one value to a finite float."""
    try:
        result = float(value)
    except (TypeError, ValueError):
        return 0.0
    return result if math.isfinite(result) else 0.0


def _finite_or_default(value: object, default: float = 0.0) -> float:
    """Return value as a finite float, otherwise default."""
    try:
        result = float(value)
    except (TypeError, ValueError):
        return default
    return result if math.isfinite(result) else default


def _as_float_list(value: object) -> list[float]:
    """Convert scalar or iterable input to finite floats."""
    if isinstance(value, str) or not isinstance(value, Iterable):
        return [_to_float(value)]
    return [_to_float(item) for item in value]
