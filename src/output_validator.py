"""Validation helpers for generated CSV outputs."""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd


REQUIRED_SCORED_CANDIDATE_COLUMNS = [
    "symbol",
    "close",
    "spread_pct",
    "pre_market_gap_pct",
    "total_score",
    "grade",
    "entry_candidate_price",
    "entry_status",
    "recommended_stop_loss",
    "risk_per_share",
    "take_profit_1",
    "take_profit_2",
    "risk_reward_ratio",
    "risk_warning",
    "trade_allowed",
]

PRICE_COLUMNS = [
    "close",
    "open",
    "high",
    "low",
    "bid",
    "ask",
    "entry_candidate_price",
    "recommended_stop_loss",
    "take_profit_1",
    "take_profit_2",
    "resistance_take_profit",
]


def validate_scored_candidates(
    df: pd.DataFrame,
    logger: logging.Logger | None = None,
) -> list[str]:
    """Validate scored_candidates.csv content before saving.

    이상값은 저장을 중단하지 않고 warning 로그로 남긴다. MVP에서는 데이터 품질
    문제를 숨기지 않는 것이 우선이기 때문이다.
    """
    warnings: list[str] = []

    if df.empty:
        warnings.append("scored_candidates output is empty")
        _log_warnings(warnings, logger)
        return warnings

    missing_columns = [col for col in REQUIRED_SCORED_CANDIDATE_COLUMNS if col not in df.columns]
    if missing_columns:
        warnings.append(f"scored_candidates missing required columns: {missing_columns}")

    _check_nan_values(df, warnings)
    _check_infinite_values(df, warnings)
    _check_price_values(df, warnings)
    _check_spread_values(df, warnings)
    _check_trade_plan_values(df, warnings)

    _log_warnings(warnings, logger)
    return warnings


def _check_nan_values(df: pd.DataFrame, warnings: list[str]) -> None:
    """Warn when required columns contain NaN values."""
    for column in REQUIRED_SCORED_CANDIDATE_COLUMNS:
        if column in df.columns:
            count = int(df[column].isna().sum())
            if count > 0:
                warnings.append(f"{column} contains {count} NaN values")


def _check_infinite_values(df: pd.DataFrame, warnings: list[str]) -> None:
    """Warn when numeric columns contain infinite values."""
    for column in df.columns:
        numeric = pd.to_numeric(df[column], errors="coerce")
        if np.isinf(numeric).any():
            count = int(np.isinf(numeric).sum())
            warnings.append(f"{column} contains {count} infinite values")


def _check_price_values(df: pd.DataFrame, warnings: list[str]) -> None:
    """Warn on non-positive price values."""
    for column in PRICE_COLUMNS:
        if column in df.columns:
            numeric = pd.to_numeric(df[column], errors="coerce")
            invalid = numeric.notna() & (numeric <= 0)
            if invalid.any():
                symbols = _symbols_for_mask(df, invalid)
                warnings.append(f"{column} has non-positive values for symbols: {symbols}")


def _check_spread_values(df: pd.DataFrame, warnings: list[str]) -> None:
    """Warn on abnormal spread values."""
    if "spread_pct" not in df.columns:
        return
    spread = pd.to_numeric(df["spread_pct"], errors="coerce")
    abnormal = spread.isna() | (spread < 0) | (spread > 5)
    wide = spread > 0.5
    if abnormal.any():
        warnings.append(f"spread_pct has abnormal values for symbols: {_symbols_for_mask(df, abnormal)}")
    if wide.any():
        warnings.append(f"spread_pct is above 0.5% for symbols: {_symbols_for_mask(df, wide)}")


def _check_trade_plan_values(df: pd.DataFrame, warnings: list[str]) -> None:
    """Warn when entry, stop, take-profit, or R/R values are inconsistent."""
    required = ["entry_candidate_price", "recommended_stop_loss", "take_profit_1", "take_profit_2"]
    if not all(column in df.columns for column in required):
        return

    entry = pd.to_numeric(df["entry_candidate_price"], errors="coerce")
    stop = pd.to_numeric(df["recommended_stop_loss"], errors="coerce")
    tp1 = pd.to_numeric(df["take_profit_1"], errors="coerce")
    tp2 = pd.to_numeric(df["take_profit_2"], errors="coerce")

    stop_invalid = stop >= entry
    tp1_invalid = tp1 <= entry
    tp2_invalid = tp2 <= entry
    if stop_invalid.any():
        warnings.append(f"stop loss is not below entry for symbols: {_symbols_for_mask(df, stop_invalid)}")
    if tp1_invalid.any():
        warnings.append(f"take_profit_1 is not above entry for symbols: {_symbols_for_mask(df, tp1_invalid)}")
    if tp2_invalid.any():
        warnings.append(f"take_profit_2 is not above entry for symbols: {_symbols_for_mask(df, tp2_invalid)}")

    if "risk_reward_ratio" in df.columns:
        rr = pd.to_numeric(df["risk_reward_ratio"], errors="coerce")
        rr_invalid = rr.isna() | np.isinf(rr) | (rr < 0)
        if rr_invalid.any():
            warnings.append(f"risk_reward_ratio is invalid for symbols: {_symbols_for_mask(df, rr_invalid)}")


def _symbols_for_mask(df: pd.DataFrame, mask: pd.Series) -> list[str]:
    """Return symbol names for a boolean mask."""
    if "symbol" not in df.columns:
        return []
    return df.loc[mask, "symbol"].astype(str).head(20).tolist()


def _log_warnings(warnings: list[str], logger: logging.Logger | None) -> None:
    """Emit warning messages with the configured logger."""
    if logger is None:
        return
    for message in warnings:
        logger.warning("CSV validation warning: %s", message)

