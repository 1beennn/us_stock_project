"""Technical indicator calculations."""

from __future__ import annotations

import numpy as np
import pandas as pd


def add_sma(df: pd.DataFrame, windows: tuple[int, ...] = (9, 20, 50, 200)) -> pd.DataFrame:
    """Add simple moving average columns."""
    if df.empty:
        return df.copy()
    result = _prepare_market_df(df)
    for window in windows:
        result[f"sma_{window}"] = (
            result.groupby("symbol")["close"]
            .transform(lambda s: s.rolling(window=window, min_periods=1).mean())
        )
    return result


def add_ema(df: pd.DataFrame, spans: tuple[int, ...] = (9, 20, 50, 200)) -> pd.DataFrame:
    """Add exponential moving average columns."""
    if df.empty:
        return df.copy()
    result = _prepare_market_df(df)
    for span in spans:
        result[f"ema_{span}"] = (
            result.groupby("symbol")["close"]
            .transform(lambda s: s.ewm(span=span, adjust=False, min_periods=1).mean())
        )
    return result


def add_vwap(df: pd.DataFrame) -> pd.DataFrame:
    """Add VWAP based on cumulative price-volume values per symbol."""
    if df.empty:
        return df.copy()
    result = _prepare_market_df(df)
    typical_price = (result["high"] + result["low"] + result["close"]) / 3
    result["_pv"] = typical_price * result["volume"]
    result["_cum_pv"] = result.groupby("symbol")["_pv"].cumsum()
    result["_cum_volume"] = result.groupby("symbol")["volume"].cumsum().replace(0, np.nan)
    result["vwap"] = result["_cum_pv"] / result["_cum_volume"]
    return result.drop(columns=["_pv", "_cum_pv", "_cum_volume"])


def add_rsi(df: pd.DataFrame, window: int = 14) -> pd.DataFrame:
    """Add RSI and RSI momentum flags."""
    if df.empty:
        return df.copy()
    result = _prepare_market_df(df)

    def calculate(group: pd.Series) -> pd.Series:
        delta = group.diff()
        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)
        avg_gain = gain.rolling(window=window, min_periods=1).mean()
        avg_loss = loss.rolling(window=window, min_periods=1).mean().replace(0, np.nan)
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return rsi.fillna(50)

    result["rsi"] = result.groupby("symbol")["close"].transform(calculate)
    result["rsi_prev"] = result.groupby("symbol")["rsi"].shift(1)
    result["rsi_cross_50"] = (result["rsi_prev"] < 50) & (result["rsi"] >= 50)
    result["rsi_oversold_recovery"] = (result["rsi_prev"] <= 30) & (result["rsi"] > 30)
    return result


def add_macd(
    df: pd.DataFrame,
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
) -> pd.DataFrame:
    """Add MACD line, signal line, histogram, and bullish turn flags."""
    if df.empty:
        return df.copy()
    result = _prepare_market_df(df)
    fast_ema = result.groupby("symbol")["close"].transform(
        lambda s: s.ewm(span=fast, adjust=False, min_periods=1).mean()
    )
    slow_ema = result.groupby("symbol")["close"].transform(
        lambda s: s.ewm(span=slow, adjust=False, min_periods=1).mean()
    )
    result["macd"] = fast_ema - slow_ema
    result["macd_signal"] = result.groupby("symbol")["macd"].transform(
        lambda s: s.ewm(span=signal, adjust=False, min_periods=1).mean()
    )
    result["macd_hist"] = result["macd"] - result["macd_signal"]
    result["macd_hist_prev"] = result.groupby("symbol")["macd_hist"].shift(1)
    result["macd_bullish_cross"] = (
        (result.groupby("symbol")["macd"].shift(1) <= result.groupby("symbol")["macd_signal"].shift(1))
        & (result["macd"] > result["macd_signal"])
    )
    result["macd_hist_turn_positive"] = (result["macd_hist_prev"] < 0) & (result["macd_hist"] > 0)
    return result


def add_stochastic(df: pd.DataFrame, k_window: int = 14, d_window: int = 3) -> pd.DataFrame:
    """Add Stochastic Oscillator %K and %D."""
    if df.empty:
        return df.copy()
    result = _prepare_market_df(df)
    low_min = result.groupby("symbol")["low"].transform(
        lambda s: s.rolling(window=k_window, min_periods=1).min()
    )
    high_max = result.groupby("symbol")["high"].transform(
        lambda s: s.rolling(window=k_window, min_periods=1).max()
    )
    denominator = (high_max - low_min).replace(0, np.nan)
    result["stoch_k"] = ((result["close"] - low_min) / denominator * 100).fillna(50)
    result["stoch_d"] = result.groupby("symbol")["stoch_k"].transform(
        lambda s: s.rolling(window=d_window, min_periods=1).mean()
    )
    result["stoch_k_prev"] = result.groupby("symbol")["stoch_k"].shift(1)
    result["stoch_d_prev"] = result.groupby("symbol")["stoch_d"].shift(1)
    result["stoch_bullish_cross"] = (
        (result["stoch_k_prev"] <= result["stoch_d_prev"]) & (result["stoch_k"] > result["stoch_d"])
    )
    return result


def add_atr(df: pd.DataFrame, window: int = 14) -> pd.DataFrame:
    """Add Average True Range."""
    if df.empty:
        return df.copy()
    result = _prepare_market_df(df)
    atr_frames = []
    for _, group in result.groupby("symbol", sort=False):
        group = group.copy()
        previous_close = group["close"].shift(1)
        true_range = pd.concat(
            [
                group["high"] - group["low"],
                (group["high"] - previous_close).abs(),
                (group["low"] - previous_close).abs(),
            ],
            axis=1,
        ).max(axis=1)
        group["atr"] = true_range.rolling(window=window, min_periods=1).mean()
        atr_frames.append(group)
    return pd.concat(atr_frames).sort_index()


def add_volume_change_rate(df: pd.DataFrame) -> pd.DataFrame:
    """Add percentage change in volume per symbol."""
    if df.empty:
        return df.copy()
    result = _prepare_market_df(df)
    result["volume_change_rate"] = (
        result.groupby("symbol")["volume"].pct_change().replace([np.inf, -np.inf], np.nan).fillna(0) * 100
    )
    return result


def add_relative_volume(df: pd.DataFrame, window: int = 20) -> pd.DataFrame:
    """Add Relative Volume using recent rolling average volume.

    avg_volume 컬럼이 없으면 샘플 데이터의 최근 rolling 평균을 사용한다.
    """
    if df.empty:
        return df.copy()
    result = _prepare_market_df(df)
    if "avg_volume" in result.columns:
        avg_volume = pd.to_numeric(result["avg_volume"], errors="coerce")
    else:
        avg_volume = result.groupby("symbol")["volume"].transform(
            lambda s: s.shift(1).rolling(window=window, min_periods=3).mean()
        )
        fallback = result.groupby("symbol")["volume"].transform("mean")
        avg_volume = avg_volume.fillna(fallback)
    result["avg_volume"] = avg_volume.replace(0, np.nan)
    result["relative_volume"] = (result["volume"] / result["avg_volume"]).replace(
        [np.inf, -np.inf], np.nan
    )
    result["relative_volume"] = result["relative_volume"].fillna(1.0)
    return result


def add_high_breakout(df: pd.DataFrame, lookback: int = 20) -> pd.DataFrame:
    """Add prior high, swing low, and high breakout flags."""
    if df.empty:
        return df.copy()
    result = _prepare_market_df(df)
    result["prior_high"] = result.groupby("symbol")["high"].transform(
        lambda s: s.shift(1).rolling(window=lookback, min_periods=1).max()
    )
    result["rolling_swing_low"] = result.groupby("symbol")["low"].transform(
        lambda s: s.shift(1).rolling(window=5, min_periods=1).min()
    )
    result["high_breakout"] = result["close"] > result["prior_high"].fillna(result["close"] * 10)
    return result


def add_price_action_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add candle and price action features used by scoring."""
    if df.empty:
        return df.copy()
    result = _prepare_market_df(df)
    candle_range = (result["high"] - result["low"]).replace(0, np.nan)
    result["close_position_in_range"] = ((result["close"] - result["low"]) / candle_range).fillna(0.5)
    result["close_near_high"] = result["close_position_in_range"] >= 0.75
    result["bullish_candle"] = result["close"] > result["open"]
    result["prev_open"] = result.groupby("symbol")["open"].shift(1)
    result["prev_close"] = result.groupby("symbol")["close"].shift(1)
    result["bullish_engulfing"] = (
        (result["close"] > result["open"])
        & (result["prev_close"] < result["prev_open"])
        & (result["close"] > result["prev_open"])
        & (result["open"] < result["prev_close"])
    )
    return result


def add_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Add all required indicators to a price DataFrame."""
    if df.empty:
        return df.copy()
    result = add_sma(df)
    result = add_ema(result)
    result = add_vwap(result)
    result = add_rsi(result)
    result = add_macd(result)
    result = add_stochastic(result)
    result = add_atr(result)
    result = add_volume_change_rate(result)
    result = add_relative_volume(result)
    result = add_high_breakout(result)
    result = add_price_action_features(result)
    result["dollar_volume"] = result["close"] * result["volume"]
    result["spread_pct"] = ((result["ask"] - result["bid"]) / result["close"] * 100).fillna(999)
    return result


def _prepare_market_df(df: pd.DataFrame) -> pd.DataFrame:
    """Sort market data and coerce numeric columns."""
    result = df.copy()
    if "datetime" in result.columns:
        result["datetime"] = pd.to_datetime(result["datetime"], errors="coerce")
        result = result.sort_values(["symbol", "datetime"]).reset_index(drop=True)
    numeric_cols = [
        "open",
        "high",
        "low",
        "close",
        "volume",
        "pre_market_volume",
        "pre_market_gap_pct",
        "bid",
        "ask",
    ]
    for col in numeric_cols:
        if col in result.columns:
            result[col] = pd.to_numeric(result[col], errors="coerce")
    return result

