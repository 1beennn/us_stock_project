"""Korean display helpers for reports and dashboards."""

from __future__ import annotations

import pandas as pd


ENTRY_STATUS_KO = {
    "entry_possible": "진입 가능",
    "wait_for_pullback": "눌림 대기",
    "wait_for_breakout": "돌파 대기",
    "avoid": "제외",
}

GRADE_DESCRIPTION_KO = {
    "A": "강한 관심 후보",
    "B": "관찰 후보",
    "C": "조건부 후보",
    "D": "낮은 우선순위",
}

ADD_POSITION_STATUS_KO = {
    "add_position_possible": "추가 진입 가능",
    "small_add_position_only": "소량 추가 검토",
    "no_add_position": "추가 진입 금지",
}

POSITION_STATUS_KO = {
    "open": "보유 중",
    "partial_profit_taken": "일부 익절 완료",
    "breakeven_stop_set": "본절 스탑 권고",
    "add_position_possible": "추가 진입 가능",
    "exit_warning": "청산 경고",
    "closed": "종료",
}

SENTIMENT_KO = {
    "positive": "긍정",
    "neutral": "중립",
    "negative": "부정",
}

NEWS_CATEGORY_KO = {
    "earnings": "실적",
    "contract": "계약",
    "fda": "FDA",
    "ai": "AI",
    "semiconductor": "반도체",
    "macro": "매크로",
    "sec_filing": "SEC 공시",
    "analyst_rating": "애널리스트 의견",
    "dilution": "희석/유상증자",
    "investigation": "조사/수사",
    "accounting_issue": "회계 이슈",
}

RISK_WARNING_TRANSLATIONS = {
    "none": "특이 경고 없음",
    "score below 60": "점수 60점 미만",
    "price below $5": "주가 5달러 미만",
    "bid-ask spread above 0.5%": "매수·매도 호가 스프레드 0.5% 초과",
    "overheated gap above 20%": "프리마켓 갭 상승률 20% 이상 과열",
    "negative or risk news present": "부정적 뉴스 또는 위험 뉴스 존재",
    "invalid stop loss: risk per share is not positive": "손절가 오류: 주당 리스크가 양수가 아님",
    "stop-loss width above configured limit": "손절폭이 설정 한도 초과",
    "risk-reward ratio below 1.5R": "손익비 1.5R 미만",
    "entry status is avoid": "진입 상태가 제외",
    "position size capped by max position value": "최대 포지션 금액 기준으로 수량 제한",
}

CANDIDATE_COLUMN_LABELS_KO = {
    "symbol": "티커",
    "close": "현재가",
    "score": "점수",
    "total_score": "점수",
    "grade": "등급",
    "grade_description_ko": "등급 설명",
    "entry_candidate_price": "진입 후보가",
    "recommended_stop_loss": "추천 손절가",
    "take_profit_1": "1차 익절가",
    "take_profit_2": "2차 익절가",
    "risk_reward_ratio": "손익비",
    "entry_status_ko": "진입 상태",
    "risk_warning_ko": "리스크 경고",
    "trade_allowed_ko": "거래 검토 가능 여부",
    "overheat_warning_ko": "과열 경고",
    "main_news_headline": "주요 뉴스",
    "risk_news_headline": "위험 뉴스",
}

POSITION_COLUMN_LABELS_KO = {
    "symbol": "티커",
    "entry_price": "진입가",
    "current_price": "현재가",
    "quantity": "수량",
    "unrealized_return_pct": "미실현 수익률(%)",
    "add_position_score": "추가 진입 점수",
    "add_position_status_ko": "추가 진입 판단",
    "recommended_add_size_pct": "권장 추가 비중",
    "exit_warning": "청산 경고",
    "exit_warning_ko": "청산 경고",
    "risk_after_add_position": "추가 후 리스크",
}


def translate_entry_status(value: object) -> str:
    """Translate an entry status code into Korean display text."""
    return ENTRY_STATUS_KO.get(str(value), str(value))


def translate_grade(value: object) -> str:
    """Translate a grade into Korean display text."""
    return GRADE_DESCRIPTION_KO.get(str(value), str(value))


def translate_add_position_status(value: object) -> str:
    """Translate an add-position status code into Korean display text."""
    return ADD_POSITION_STATUS_KO.get(str(value), str(value))


def translate_position_status(value: object) -> str:
    """Translate a position status code into Korean display text."""
    return POSITION_STATUS_KO.get(str(value), str(value))


def translate_bool(value: object, true_text: str = "예", false_text: str = "아니오") -> str:
    """Translate bool-like values into Korean display text."""
    if isinstance(value, str):
        return true_text if value.lower() in {"true", "1", "yes", "y"} else false_text
    return true_text if bool(value) else false_text


def translate_risk_warning(value: object) -> str:
    """Translate semicolon-separated risk warnings into Korean."""
    text = str(value or "none")
    if text.strip() == "":
        return "특이 경고 없음"
    parts = [part.strip() for part in text.split(";")]
    translated = [RISK_WARNING_TRANSLATIONS.get(part, part) for part in parts if part]
    return "; ".join(translated) if translated else "특이 경고 없음"


def translate_exit_warning(value: object) -> str:
    """Translate exit warning text into Korean."""
    text = str(value or "none")
    mapping = {
        "none": "특이 경고 없음",
        "9EMA lost": "9EMA 이탈",
        "VWAP lost": "VWAP 이탈",
        "previous swing low lost": "직전 저점 이탈",
        "risk news present": "위험 뉴스 발생",
    }
    parts = [part.strip() for part in text.split(";")]
    translated = [mapping.get(part, part) for part in parts if part]
    return "; ".join(translated) if translated else "특이 경고 없음"


def enrich_candidate_display(df: pd.DataFrame) -> pd.DataFrame:
    """Add Korean display columns to candidate output data."""
    if df.empty:
        return df.copy()
    result = df.copy()
    if "entry_status" in result.columns:
        result["entry_status_ko"] = result["entry_status"].apply(translate_entry_status)
    if "grade" in result.columns:
        result["grade_description_ko"] = result["grade"].apply(translate_grade)
    if "risk_warning" in result.columns:
        result["risk_warning_ko"] = result["risk_warning"].apply(translate_risk_warning)
    if "trade_allowed" in result.columns:
        result["trade_allowed_ko"] = result["trade_allowed"].apply(
            lambda value: translate_bool(value, "검토 가능", "검토 제외")
        )
    if "overheat_warning" in result.columns:
        result["overheat_warning_ko"] = result["overheat_warning"].apply(
            lambda value: translate_bool(value, "과열 주의", "해당 없음")
        )
    return result


def enrich_position_display(df: pd.DataFrame) -> pd.DataFrame:
    """Add Korean display columns to position output data."""
    if df.empty:
        return df.copy()
    result = df.copy()
    if "add_position_status" in result.columns:
        result["add_position_status_ko"] = result["add_position_status"].apply(
            translate_add_position_status
        )
    if "position_status_recommendation" in result.columns:
        result["position_status_recommendation_ko"] = result[
            "position_status_recommendation"
        ].apply(translate_position_status)
    if "exit_warning" in result.columns:
        result["exit_warning_ko"] = result["exit_warning"].apply(translate_exit_warning)
    return result


def rename_columns_korean(df: pd.DataFrame, label_map: dict[str, str]) -> pd.DataFrame:
    """Return a DataFrame with Korean column labels for display only."""
    return df.rename(columns={column: label_map.get(column, column) for column in df.columns})

