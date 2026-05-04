"""Rule-based short-term trading candidate scoring."""

from __future__ import annotations

import math

import pandas as pd

from .config import MAX_SPREAD_PCT, MIN_DOLLAR_VOLUME, OVERHEATED_GAP_PCT
from .model_formulas import calculate_dollar_volume
from .utils import assign_grade, clamp


SCORE_COLUMNS = [
    "liquidity_score",
    "rvol_score",
    "price_structure_score",
    "trend_score",
    "momentum_score",
    "price_action_score",
    "news_score",
    "risk_score",
    "total_score",
    "grade",
    "score_reason",
]


def score_candidates(candidates: pd.DataFrame, news_features: pd.DataFrame | None = None) -> pd.DataFrame:
    """Score filtered candidates on a 100-point rule-based scale."""
    if candidates.empty:
        return candidates.copy()

    df = candidates.copy()
    if news_features is not None and not news_features.empty:
        df = df.merge(news_features, on="symbol", how="left")
    for col in [
        "positive_news_count",
        "negative_news_count",
        "risk_news_count",
        "news_material_score",
    ]:
        if col not in df.columns:
            df[col] = 0
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    for col in ["main_news_headline", "risk_news_headline"]:
        if col not in df.columns:
            df[col] = ""
        df[col] = df[col].fillna("")

    scored_rows = []
    for _, row in df.iterrows():
        scores = {
            "liquidity_score": _liquidity_score(row),
            "rvol_score": _rvol_score(row),
            "price_structure_score": _price_structure_score(row),
            "trend_score": _trend_score(row),
            "momentum_score": _momentum_score(row),
            "price_action_score": _price_action_score(row),
            "news_score": _news_score(row),
            "risk_score": _risk_score(row),
        }
        total_score = round(sum(scores.values()), 2)
        grade = assign_grade(total_score)
        reason = _build_score_reason(row, scores)
        enriched = row.to_dict()
        enriched.update(scores)
        enriched["total_score"] = total_score
        enriched["score"] = total_score
        enriched["grade"] = grade
        enriched["score_reason"] = reason
        scored_rows.append(enriched)

    return pd.DataFrame(scored_rows).sort_values("total_score", ascending=False).reset_index(drop=True)


def _liquidity_score(row: pd.Series) -> float:
    dollar_volume = float(
        row.get("dollar_volume", calculate_dollar_volume(row.get("close"), row.get("volume"))) or 0
    )
    if dollar_volume < MIN_DOLLAR_VOLUME:
        return 0
    # 거래대금이 커질수록 완만하게 가산한다.
    scaled = 10 + math.log10(max(dollar_volume / MIN_DOLLAR_VOLUME, 1)) * 8
    return clamp(scaled, 10, 20)


def _rvol_score(row: pd.Series) -> float:
    rvol = float(row.get("relative_volume", 0) or 0)
    if rvol < 2:
        return clamp(rvol * 3, 0, 7)
    return clamp(8 + (rvol - 2) * 3, 8, 15)


def _price_structure_score(row: pd.Series) -> float:
    score = 0.0
    if bool(row.get("high_breakout", False)):
        score += 7
    if float(row.get("pre_market_gap_pct", 0) or 0) >= 3:
        score += 4
    prior_high = float(row.get("prior_high", 0) or 0)
    close = float(row.get("close", 0) or 0)
    if prior_high > 0 and close >= prior_high * 0.98:
        score += 2
    if float(row.get("close_position_in_range", 0) or 0) >= 0.7:
        score += 2
    return clamp(score, 0, 15)


def _trend_score(row: pd.Series) -> float:
    score = 0.0
    close = float(row.get("close", 0) or 0)
    if close > float(row.get("vwap", close + 1) or close + 1):
        score += 5
    if float(row.get("ema_9", 0) or 0) > float(row.get("ema_20", 0) or 0):
        score += 5
    if close > float(row.get("sma_20", close + 1) or close + 1):
        score += 2
    if close > float(row.get("sma_50", close + 1) or close + 1):
        score += 2
    if close > float(row.get("sma_200", close + 1) or close + 1):
        score += 1
    return clamp(score, 0, 15)


def _momentum_score(row: pd.Series) -> float:
    score = 0.0
    if bool(row.get("rsi_cross_50", False)) or bool(row.get("rsi_oversold_recovery", False)):
        score += 4
    elif float(row.get("rsi", 0) or 0) >= 55:
        score += 3
    if bool(row.get("macd_hist_turn_positive", False)) or bool(row.get("macd_bullish_cross", False)):
        score += 4
    elif float(row.get("macd_hist", 0) or 0) > 0:
        score += 2
    if bool(row.get("stoch_bullish_cross", False)):
        score += 2
    return clamp(score, 0, 10)


def _price_action_score(row: pd.Series) -> float:
    score = 0.0
    if bool(row.get("bullish_engulfing", False)):
        score += 4
    if bool(row.get("close_near_high", False)):
        score += 3
    if bool(row.get("bullish_candle", False)):
        score += 2
    if float(row.get("volume_change_rate", 0) or 0) > 20 and bool(row.get("bullish_candle", False)):
        score += 1
    return clamp(score, 0, 10)


def _news_score(row: pd.Series) -> float:
    score = float(row.get("news_material_score", 0) or 0)
    if float(row.get("positive_news_count", 0) or 0) > 0:
        score += 3
    if float(row.get("risk_news_count", 0) or 0) > 0:
        score -= 8
    return clamp(score, 0, 10)


def _risk_score(row: pd.Series) -> float:
    score = 0.0
    if float(row.get("spread_pct", 999) or 999) <= MAX_SPREAD_PCT:
        score += 2
    if float(row.get("pre_market_gap_pct", 0) or 0) < OVERHEATED_GAP_PCT:
        score += 1
    if float(row.get("risk_news_count", 0) or 0) == 0:
        score += 2
    return clamp(score, 0, 5)


def _build_score_reason(row: pd.Series, scores: dict[str, float]) -> str:
    reasons = []
    if bool(row.get("high_breakout", False)):
        reasons.append("high breakout")
    if float(row.get("relative_volume", 0) or 0) >= 2:
        reasons.append(f"RVOL {float(row.get('relative_volume')):.2f}")
    if float(row.get("news_score", scores.get("news_score", 0)) or scores.get("news_score", 0)) > 0:
        reasons.append("positive material/news")
    if float(row.get("risk_news_count", 0) or 0) > 0:
        reasons.append("risk news present")
    if not reasons:
        reasons.append("rule-based score generated")
    return "; ".join(reasons)
