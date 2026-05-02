"""Shared utility helpers."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd


def setup_logging(log_file: Path | None = None) -> logging.Logger:
    """Configure console and optional file logging."""
    logger = logging.getLogger("us_stock_trading_support")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    if log_file is not None:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


def empty_dataframe(columns: Iterable[str]) -> pd.DataFrame:
    """Return an empty DataFrame with stable columns."""
    return pd.DataFrame(columns=list(columns))


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Divide while protecting against zero, NaN, and infinite values."""
    try:
        if denominator == 0 or pd.isna(denominator):
            return default
        value = numerator / denominator
        if np.isfinite(value):
            return float(value)
        return default
    except Exception:
        return default


def clamp(value: float, lower: float, upper: float) -> float:
    """Clamp a numeric value into a fixed range."""
    return max(lower, min(upper, float(value)))


def latest_rows_by_symbol(df: pd.DataFrame) -> pd.DataFrame:
    """Return the most recent row for each symbol."""
    if df.empty or "symbol" not in df.columns:
        return df.copy()
    working = df.copy()
    if "datetime" in working.columns:
        working["datetime"] = pd.to_datetime(working["datetime"], errors="coerce")
        working = working.sort_values(["symbol", "datetime"])
    return working.groupby("symbol", as_index=False).tail(1).reset_index(drop=True)


def assign_grade(score: float) -> str:
    """Convert a numeric score into the requested recommendation grade."""
    if score >= 85:
        return "A"
    if score >= 70:
        return "B"
    if score >= 60:
        return "C"
    return "D"


def yes_no(value: bool) -> str:
    """Return a compact text flag for reports."""
    return "yes" if bool(value) else "no"

