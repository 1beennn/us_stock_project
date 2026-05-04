"""Short-term strategy model scoring.

The models in this module evaluate candidates only. They do not place orders,
connect to brokers, or implement automated trading.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .config import MAX_SPREAD_PCT, MIN_PRE_MARKET_GAP_PCT, MIN_RVOL, OVERHEATED_GAP_PCT
from .utils import clamp


MODEL_SIGNALS = {"strong_candidate", "watch_candidate", "weak_candidate", "avoid"}


@dataclass(frozen=True)
class StrategyResult:
    """A normalized result from one strategy model."""

    model_name: str
    model_score: float
    model_signal: str
    entry_logic: str
    stop_logic: str
    take_profit_logic: str
    risk_notes: str


class BaseStrategyModel:
    """Base interface for short-term strategy models."""

    model_name = "Base Strategy Model"

    def evaluate(self, row: pd.Series) -> StrategyResult:
        """Evaluate one candidate row."""
        raise NotImplementedError

    def _signal(self, score: float) -> str:
        if score >= 80:
            return "strong_candidate"
        if score >= 60:
            return "watch_candidate"
        if score >= 35:
            return "weak_candidate"
        return "avoid"


class MomentumBreakoutModel(BaseStrategyModel):
    """Momentum breakout strategy model."""

    model_name = "Momentum Breakout Model"

    def evaluate(self, row: pd.Series) -> StrategyResult:
        close = _num(row, "close")
        prior_high = _num(row, "prior_high", close)
        near_high = bool(row.get("high_breakout", False)) or close >= prior_high * 0.98
        score = 0.0
        reasons = []
        if close > _num(row, "vwap", close + 1):
            score += 20
            reasons.append("price above VWAP")
        if _num(row, "ema_9") > _num(row, "ema_20"):
            score += 20
            reasons.append("9EMA above 20EMA")
        if _num(row, "relative_volume") >= MIN_RVOL:
            score += 20
            reasons.append("RVOL above 2")
        if near_high:
            score += 20
            reasons.append("breakout or near prior high")
        if _has_positive_material(row):
            score += 10
            reasons.append("positive material or sector momentum")
        if bool(row.get("close_near_high", False)):
            score += 5
        if _num(row, "risk_news_count") > 0:
            score -= 20
            reasons.append("risk news present")
        score = round(clamp(score, 0, 100), 2)
        return StrategyResult(
            model_name=self.model_name,
            model_score=score,
            model_signal=self._signal(score),
            entry_logic="Breakout continuation above VWAP and prior high area",
            stop_logic="Stop below reclaimed prior high, VWAP, or ATR support",
            take_profit_logic="Scale near 1R and trail remaining position toward 2R",
            risk_notes=_join_notes(reasons),
        )


class PullbackContinuationModel(BaseStrategyModel):
    """Pullback continuation strategy model."""

    model_name = "Pullback Continuation Model"

    def evaluate(self, row: pd.Series) -> StrategyResult:
        close = _num(row, "close")
        vwap = _num(row, "vwap", close)
        ema9 = _num(row, "ema_9", close)
        support_distance = min(_pct_distance(close, vwap), _pct_distance(close, ema9))
        score = 0.0
        reasons = []
        if _num(row, "pre_market_gap_pct") >= MIN_PRE_MARKET_GAP_PCT or _num(row, "relative_volume") >= 1.5:
            score += 15
            reasons.append("prior strength present")
        if support_distance <= 1.5:
            score += 25
            reasons.append("near VWAP or 9EMA support")
        if _num(row, "volume_change_rate") < 0:
            score += 15
            reasons.append("volume cooled during pullback")
        if bool(row.get("bullish_candle", False)):
            score += 15
            reasons.append("bullish candle turn")
        if bool(row.get("rsi_cross_50", False)) or _num(row, "rsi") >= 50:
            score += 10
            reasons.append("RSI above or reclaiming 50")
        if bool(row.get("macd_hist_turn_positive", False)) or _num(row, "macd_hist") > _num(row, "macd_hist_prev"):
            score += 10
            reasons.append("MACD improving")
        if close < vwap:
            score -= 20
            reasons.append("price below VWAP")
        score = round(clamp(score, 0, 100), 2)
        return StrategyResult(
            model_name=self.model_name,
            model_score=score,
            model_signal=self._signal(score),
            entry_logic="Continuation entry near VWAP or 9EMA after a controlled pullback",
            stop_logic="Stop below support area and recent swing low",
            take_profit_logic="Take partial profit near prior high, then use 1R/2R framework",
            risk_notes=_join_notes(reasons),
        )


class GapAndHoldModel(BaseStrategyModel):
    """Gap and hold strategy model."""

    model_name = "Gap and Hold Model"

    def evaluate(self, row: pd.Series) -> StrategyResult:
        gap = _num(row, "pre_market_gap_pct")
        close = _num(row, "close")
        score = 0.0
        reasons = []
        if gap >= MIN_PRE_MARKET_GAP_PCT:
            score += 30
            reasons.append("premarket gap above 3%")
        if close > _num(row, "open"):
            score += 15
            reasons.append("gap holding above open")
        if close > _num(row, "vwap", close + 1):
            score += 20
            reasons.append("price above VWAP")
        if _num(row, "spread_pct", 999) <= MAX_SPREAD_PCT:
            score += 15
            reasons.append("spread stable")
        if _num(row, "relative_volume") >= MIN_RVOL:
            score += 10
            reasons.append("RVOL confirms interest")
        if gap >= OVERHEATED_GAP_PCT:
            score -= 25
            reasons.append("gap above 20% overheated")
        score = round(clamp(score, 0, 100), 2)
        return StrategyResult(
            model_name=self.model_name,
            model_score=score,
            model_signal=self._signal(score),
            entry_logic="Gap continuation only while price holds VWAP and opening range",
            stop_logic="Stop below VWAP or opening range failure",
            take_profit_logic="Use staged profit taking because gap names can reverse quickly",
            risk_notes=_join_notes(reasons),
        )


class MeanReversionCautionModel(BaseStrategyModel):
    """Low-priority mean reversion caution model."""

    model_name = "Mean Reversion Caution Model"

    def evaluate(self, row: pd.Series) -> StrategyResult:
        close = _num(row, "close")
        score = 0.0
        reasons = ["low priority caution model"]
        if bool(row.get("rsi_oversold_recovery", False)) or 30 < _num(row, "rsi") < 50:
            score += 25
            reasons.append("RSI oversold recovery")
        if _num(row, "atr") / close * 100 >= 2 if close > 0 else False:
            score += 10
            reasons.append("volatility rebound candidate")
        if close < _num(row, "vwap", close + 1):
            score -= 15
            reasons.append("risk warning: below VWAP")
        if _num(row, "ema_9") < _num(row, "ema_20"):
            score -= 15
            reasons.append("risk warning: short-term downtrend")
        score = round(clamp(score, 0, 55), 2)
        return StrategyResult(
            model_name=self.model_name,
            model_score=score,
            model_signal=self._signal(score),
            entry_logic="Only monitor rebound attempts after oversold recovery",
            stop_logic="Avoid or use tight invalidation below recent low",
            take_profit_logic="Prefer quick mean-reversion target, not trend extension",
            risk_notes=_join_notes(reasons),
        )


def default_strategy_models() -> list[BaseStrategyModel]:
    """Return the default model comparison set."""
    return [
        MomentumBreakoutModel(),
        PullbackContinuationModel(),
        GapAndHoldModel(),
        MeanReversionCautionModel(),
    ]


def evaluate_all_models(row: pd.Series) -> list[StrategyResult]:
    """Evaluate every strategy model for one candidate row."""
    return [model.evaluate(row) for model in default_strategy_models()]


def add_best_strategy_model(candidates: pd.DataFrame) -> pd.DataFrame:
    """Attach best_model, model_score, model_signal, and model_reason columns."""
    if candidates.empty:
        result = candidates.copy()
        for col in ["best_model", "model_score", "model_signal", "model_reason"]:
            if col not in result.columns:
                result[col] = []
        return result

    rows = []
    for _, row in candidates.iterrows():
        enriched = row.to_dict()
        results = evaluate_all_models(row)
        best = max(results, key=lambda item: item.model_score)
        enriched["best_model"] = best.model_name
        enriched["model_score"] = best.model_score
        enriched["model_signal"] = best.model_signal
        enriched["model_reason"] = best.risk_notes
        rows.append(enriched)
    return pd.DataFrame(rows)


def _has_positive_material(row: pd.Series) -> bool:
    return (
        _num(row, "positive_news_count") > 0
        or _num(row, "news_material_score") > 0
        or str(row.get("sector", "")).lower() in {"technology", "semiconductor", "software"}
    )


def _num(row: pd.Series, key: str, default: float = 0.0) -> float:
    try:
        value = float(row.get(key, default))
    except (TypeError, ValueError):
        return default
    return value if pd.notna(value) else default


def _pct_distance(value: float, reference: float) -> float:
    if reference <= 0:
        return 999.0
    return abs(value - reference) / reference * 100


def _join_notes(reasons: list[str]) -> str:
    return "; ".join(reasons) if reasons else "model conditions evaluated"
