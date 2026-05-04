"""Model-level performance analysis from backtest trade results."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from .backtester import generate_mock_trade_results
from .config import MODEL_PERFORMANCE_SUMMARY_PATH
from .model_formulas import calculate_expectancy, calculate_profit_factor
from .strategy_models import default_strategy_models


PERFORMANCE_COLUMNS = [
    "model_name",
    "total_trades",
    "win_rate",
    "average_return",
    "average_win",
    "average_loss",
    "profit_factor",
    "expectancy",
    "max_drawdown",
    "average_r_multiple",
    "median_r_multiple",
    "consecutive_losses",
    "sharpe_ratio",
    "sortino_ratio",
    "trade_frequency",
    "slippage_adjusted_return",
    "pass_fail_status",
    "notes",
]


def analyze_model_performance(
    price_data: pd.DataFrame,
    recommendations: pd.DataFrame,
    output_path=MODEL_PERFORMANCE_SUMMARY_PATH,
) -> pd.DataFrame:
    """Create and save model-level performance summary."""
    trades = generate_mock_trade_results(price_data, recommendations)
    summary = summarize_model_performance(trades)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(output_path, index=False)
    return summary


def summarize_model_performance(trades: pd.DataFrame) -> pd.DataFrame:
    """Summarize performance metrics for every strategy model."""
    rows = []
    model_names = [model.model_name for model in default_strategy_models()]
    for model_name in model_names:
        model_trades = (
            trades[trades["model_name"] == model_name].copy()
            if not trades.empty and "model_name" in trades.columns
            else pd.DataFrame(columns=["return", "slippage_adjusted_return", "r_multiple"])
        )
        rows.append(_summarize_one_model(model_name, model_trades))
    return pd.DataFrame(rows, columns=PERFORMANCE_COLUMNS)


def _summarize_one_model(model_name: str, trades: pd.DataFrame) -> dict[str, object]:
    returns = _safe_series(trades, "return")
    adjusted_returns = _safe_series(trades, "slippage_adjusted_return")
    r_multiples = _safe_series(trades, "r_multiple")
    total = int(len(returns))
    wins = returns[returns > 0]
    losses = returns[returns <= 0]
    win_rate = len(wins) / total if total else 0.0
    average_return = _safe_mean(returns)
    average_win = _safe_mean(wins)
    average_loss = _safe_mean(losses)
    equity_curve = (1 + returns).cumprod() if total else pd.Series(dtype=float)
    drawdown = equity_curve / equity_curve.cummax() - 1 if total else pd.Series(dtype=float)
    max_drawdown = _safe_min(drawdown)
    profit_factor = calculate_profit_factor(wins.sum() if not wins.empty else 0, losses.sum() if not losses.empty else 0)
    expectancy = calculate_expectancy(win_rate, average_win, average_loss)
    sharpe = _ratio(returns.mean(), returns.std(ddof=0)) if total else 0.0
    downside = returns[returns < 0]
    sortino = _ratio(returns.mean(), downside.std(ddof=0)) if total and not downside.empty else 0.0
    status, notes = _status_and_notes(total, profit_factor, expectancy, max_drawdown)
    return {
        "model_name": model_name,
        "total_trades": total,
        "win_rate": _pct(win_rate),
        "average_return": _pct(average_return),
        "average_win": _pct(average_win),
        "average_loss": _pct(average_loss),
        "profit_factor": _round(profit_factor),
        "expectancy": _pct(expectancy),
        "max_drawdown": _pct(max_drawdown),
        "average_r_multiple": _round(_safe_mean(r_multiples)),
        "median_r_multiple": _round(float(r_multiples.median()) if not r_multiples.empty else 0.0),
        "consecutive_losses": _max_consecutive_losses(returns),
        "sharpe_ratio": _round(sharpe),
        "sortino_ratio": _round(sortino),
        "trade_frequency": _round(float(total)),
        "slippage_adjusted_return": _pct(_safe_mean(adjusted_returns)),
        "pass_fail_status": status,
        "notes": notes,
    }


def _status_and_notes(
    total_trades: int,
    profit_factor: float,
    expectancy: float,
    max_drawdown: float,
) -> tuple[str, str]:
    if total_trades < 3:
        return "insufficient_sample", "fewer than 3 mock trades; use only as a structure check"
    if profit_factor >= 1.3 and expectancy > 0 and max_drawdown >= -0.1:
        return "pass_candidate", "metrics meet initial research thresholds"
    return "fail_or_watch", "metrics do not meet all initial research thresholds"


def _safe_series(df: pd.DataFrame, column: str) -> pd.Series:
    if df.empty or column not in df.columns:
        return pd.Series(dtype=float)
    return pd.to_numeric(df[column], errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()


def _safe_mean(values: pd.Series) -> float:
    return float(values.mean()) if not values.empty and math.isfinite(float(values.mean())) else 0.0


def _safe_min(values: pd.Series) -> float:
    return float(values.min()) if not values.empty and math.isfinite(float(values.min())) else 0.0


def _ratio(numerator: object, denominator: object) -> float:
    try:
        denominator_value = float(denominator)
        value = float(numerator) / denominator_value
    except (TypeError, ValueError, ZeroDivisionError):
        return 0.0
    return value if math.isfinite(value) else 0.0


def _max_consecutive_losses(returns: pd.Series) -> int:
    max_count = 0
    current = 0
    for value in returns:
        if value <= 0:
            current += 1
            max_count = max(max_count, current)
        else:
            current = 0
    return max_count


def _pct(value: object) -> float:
    return _round(float(value) * 100)


def _round(value: object) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    return round(number, 2) if math.isfinite(number) else 0.0
