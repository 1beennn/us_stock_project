"""Simple backtest scaffold for the MVP."""

from __future__ import annotations

import numpy as np
import pandas as pd


BACKTEST_METRIC_COLUMNS = [
    "total_trades",
    "win_rate",
    "average_return",
    "average_win",
    "average_loss",
    "profit_factor",
    "max_drawdown",
    "average_r_multiple",
    "consecutive_losses",
    "expectancy",
]


def run_simple_backtest(
    price_data: pd.DataFrame,
    recommendations: pd.DataFrame,
    commission_pct: float = 0.0005,
    slippage_pct: float = 0.001,
) -> dict[str, float]:
    """Run a minimal educational backtest structure.

    이 MVP에서는 추천 시점 이후의 충분한 미래 데이터가 없을 수 있으므로,
    구조 검증용 단순 시뮬레이션으로 제한한다.
    """
    if price_data.empty or recommendations.empty:
        return _empty_metrics()

    results = generate_mock_trade_results(price_data, recommendations, commission_pct, slippage_pct)
    if results.empty:
        return _empty_metrics()
    return _calculate_metrics(results)


def generate_mock_trade_results(
    price_data: pd.DataFrame,
    recommendations: pd.DataFrame,
    commission_pct: float = 0.0005,
    slippage_pct: float = 0.001,
) -> pd.DataFrame:
    """Generate mock trade-level results for backtest and model analysis.

    This is a structural simulation for research summaries only. It does not
    execute orders or model real execution quality.
    """
    columns = ["symbol", "model_name", "return", "slippage_adjusted_return", "r_multiple"]
    if price_data.empty or recommendations.empty:
        return pd.DataFrame(columns=columns)

    results = []
    for _, rec in recommendations.iterrows():
        if str(rec.get("entry_status", "")) == "avoid":
            continue
        symbol = rec.get("symbol")
        raw_entry = float(rec.get("entry_candidate_price", 0) or 0)
        if raw_entry <= 0:
            continue
        entry = raw_entry * (1 + slippage_pct)
        stop = float(rec.get("recommended_stop_loss", 0) or 0)
        tp1 = float(rec.get("take_profit_1", 0) or 0)
        tp2 = float(rec.get("take_profit_2", 0) or 0)
        risk = max(entry - stop, 0.01)
        symbol_data = price_data[price_data["symbol"] == symbol].sort_values("datetime")
        if symbol_data.empty:
            continue
        future = symbol_data.tail(6)
        outcome_price = float(future["close"].iloc[-1])
        if (future["low"] <= stop).any():
            outcome_price = stop
        elif (future["high"] >= tp2).any():
            outcome_price = tp2
        elif (future["high"] >= tp1).any():
            outcome_price = tp1
        net_return = (outcome_price - entry) / entry - commission_pct * 2
        r_multiple = (outcome_price - entry) / risk
        results.append(
            {
                "symbol": symbol,
                "model_name": rec.get("best_model", "Unassigned Model"),
                "return": net_return,
                "slippage_adjusted_return": net_return,
                "r_multiple": r_multiple,
            }
        )

    return pd.DataFrame(results, columns=columns)


def _calculate_metrics(results: pd.DataFrame) -> dict[str, float]:
    """Calculate standard backtest summary metrics."""
    returns = results["return"]
    wins = returns[returns > 0]
    losses = returns[returns <= 0]
    equity_curve = (1 + returns).cumprod()
    rolling_peak = equity_curve.cummax()
    drawdown = equity_curve / rolling_peak - 1
    gross_profit = wins.sum()
    gross_loss = abs(losses.sum())
    consecutive_losses = _max_consecutive_losses(returns)
    win_rate = len(wins) / len(returns) if len(returns) else 0
    average_win = wins.mean() if not wins.empty else 0
    average_loss = losses.mean() if not losses.empty else 0
    expectancy = win_rate * average_win + (1 - win_rate) * average_loss
    return {
        "total_trades": int(len(returns)),
        "win_rate": float(round(win_rate * 100, 2)),
        "average_return": float(round(returns.mean() * 100, 2)),
        "average_win": float(round(average_win * 100, 2)),
        "average_loss": float(round(average_loss * 100, 2)),
        "profit_factor": float(round(gross_profit / gross_loss, 2)) if gross_loss > 0 else float("inf"),
        "max_drawdown": float(round(drawdown.min() * 100, 2)),
        "average_r_multiple": float(round(results["r_multiple"].mean(), 2)),
        "consecutive_losses": int(consecutive_losses),
        "expectancy": float(round(expectancy * 100, 2)),
    }


def _max_consecutive_losses(returns: pd.Series) -> int:
    """Return maximum consecutive losing trades."""
    max_count = 0
    current = 0
    for value in returns:
        if value <= 0:
            current += 1
            max_count = max(max_count, current)
        else:
            current = 0
    return max_count


def _empty_metrics() -> dict[str, float]:
    """Return a stable empty metrics payload."""
    return {
        "total_trades": 0,
        "win_rate": 0.0,
        "average_return": 0.0,
        "average_win": 0.0,
        "average_loss": 0.0,
        "profit_factor": 0.0,
        "max_drawdown": 0.0,
        "average_r_multiple": 0.0,
        "consecutive_losses": 0,
        "expectancy": 0.0,
    }
