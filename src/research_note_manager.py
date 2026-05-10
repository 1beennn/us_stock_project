"""Research note helpers for strategy ideas and prompt candidates.

This module manages user-authored summaries and idea notes only. Research
notes are not investment recommendations and must not be used as trading
logic until backtesting and validation harness checks are completed.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RESEARCH_DATA_DIR = PROJECT_ROOT / "data" / "research"
RESEARCH_DOCS_DIR = PROJECT_ROOT / "docs" / "research"
YOUTUBE_NOTES_PATH = RESEARCH_DATA_DIR / "youtube_notes_template.csv"
PROMPT_LIBRARY_PATH = RESEARCH_DATA_DIR / "prompt_library.md"
YOUTUBE_GUIDE_PATH = RESEARCH_DOCS_DIR / "youtube_sources_guide_ko.md"

RESEARCH_NOTE_COLUMNS = [
    "source_id",
    "source_type",
    "video_title",
    "channel_name",
    "video_url",
    "watched_date",
    "topic",
    "key_idea",
    "mathematical_model",
    "trading_rule_candidate",
    "prompt_candidate",
    "risk_note",
    "implementation_status",
    "validation_status",
    "related_model",
    "created_at",
    "updated_at",
]

ALLOWED_SOURCE_TYPES = {"youtube", "lecture", "blog", "paper", "book", "memo"}
ALLOWED_IMPLEMENTATION_STATUSES = {"idea", "planned", "in_backtest", "implemented", "rejected"}
ALLOWED_VALIDATION_STATUSES = {
    "not_tested",
    "backtest_required",
    "harness_required",
    "passed",
    "failed",
    "insufficient_data",
}
PENDING_VALIDATION_STATUSES = {"not_tested", "backtest_required", "harness_required", "insufficient_data"}

RESEARCH_NOTICE = (
    "연구 메모는 외부 학습 자료에서 얻은 아이디어를 정리한 것이며, "
    "백테스트와 검증 하네스를 거치기 전에는 실제 매매 판단에 사용하지 않습니다."
)

DEFAULT_PROMPT_LIBRARY = """# 투자 전략 연구 프롬프트 라이브러리

이 문서는 외부 학습 자료에서 얻은 아이디어를 자동매매가 아닌 의사결정 지원 시스템 관점에서 정리하기 위한 프롬프트 모음입니다.

## 1. 전략 아이디어 분석 프롬프트

다음 투자 전략 아이디어를 자동매매가 아닌 의사결정 지원 시스템 관점에서 분석해줘. 진입 조건, 청산 조건, 리스크 조건, 필요한 데이터, 백테스트 방법, 과최적화 위험을 나누어 정리해줘.

## 2. 수학적 모델 정리 프롬프트

다음 전략 아이디어를 수학적 모델로 정리해줘. 입력 변수, 계산식, 임계값, 점수화 방식, 예외 조건, 검증에 필요한 데이터를 구분해서 설명해줘. 수익 보장 표현은 사용하지 말고 연구 가설로만 정리해줘.

## 3. 백테스트 설계 프롬프트

다음 전략 후보를 백테스트하려면 어떤 데이터, 기간, 거래 비용, 슬리피지 가정, 진입/청산 규칙, 성과 지표가 필요한지 설계해줘. 생존자 편향, 룩어헤드 편향, 과최적화 위험도 함께 점검해줘.

## 4. 리스크 관리 검토 프롬프트

다음 전략 후보의 리스크 관리 조건을 검토해줘. 손절 기준, 포지션 사이징, 최대 손실 제한, 스프레드 제한, 거래량 제한, 악재 뉴스 제한, 손익비 기준을 의사결정 지원 시스템에 맞게 정리해줘.

## 5. 하네스 검증 프롬프트

다음 전략 후보를 validation harness에서 검증하려면 어떤 필수 컬럼, 데이터 품질 검사, 추천 로직 시나리오, fail/warning 기준이 필요한지 제안해줘. 검증 기준은 실제 매매 신호가 아니라 시스템 안정성 점검 기준으로 작성해줘.

## 6. 과최적화 방지 검토 프롬프트

다음 백테스트 결과가 과최적화되었을 가능성을 검토해줘. 표본 수, 파라미터 수, 시장 국면, 종목 편향, 거래 비용, 워크포워드 검증, 아웃오브샘플 테스트 관점에서 위험 요소를 정리해줘.

## 7. PDF 리포트 개선 프롬프트

다음 분석 결과를 투자 권유가 아닌 의사결정 지원 리포트로 요약하려면 어떤 섹션, 표, 리스크 문구, 한계 설명이 필요한지 제안해줘. 전체 종목은 요약 중심으로 두고 상세 결과는 CSV에 남기는 구조로 정리해줘.

## 8. 대시보드 개선 프롬프트

다음 분석 CSV를 사용자가 직관적으로 이해할 수 있는 Streamlit 대시보드로 보여주려면 어떤 탭, KPI, 필터, 차트, 안내 문구가 필요한지 제안해줘. 한국어 사용자-facing 문구와 투자 유의사항을 포함해줘.
"""


def ensure_research_files() -> None:
    """Create research directories and baseline files when missing."""
    RESEARCH_DATA_DIR.mkdir(parents=True, exist_ok=True)
    RESEARCH_DOCS_DIR.mkdir(parents=True, exist_ok=True)
    if not YOUTUBE_NOTES_PATH.exists():
        pd.DataFrame(columns=RESEARCH_NOTE_COLUMNS).to_csv(YOUTUBE_NOTES_PATH, index=False)
    if not PROMPT_LIBRARY_PATH.exists():
        PROMPT_LIBRARY_PATH.write_text(DEFAULT_PROMPT_LIBRARY, encoding="utf-8")
    if not YOUTUBE_GUIDE_PATH.exists():
        YOUTUBE_GUIDE_PATH.write_text(_default_youtube_guide(), encoding="utf-8")


def load_research_notes(path: Path = YOUTUBE_NOTES_PATH) -> pd.DataFrame:
    """Load research notes, creating an empty template if needed."""
    ensure_research_files()
    if not path.exists():
        pd.DataFrame(columns=RESEARCH_NOTE_COLUMNS).to_csv(path, index=False)
    try:
        df = pd.read_csv(path)
    except Exception:
        return pd.DataFrame(columns=RESEARCH_NOTE_COLUMNS)
    return _normalize_research_notes(df)


def save_research_notes(df: pd.DataFrame, path: Path = YOUTUBE_NOTES_PATH) -> Path:
    """Save research notes with stable columns and timestamp fields."""
    ensure_research_files()
    notes = _normalize_research_notes(df)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if not notes.empty:
        if "created_at" in notes.columns:
            notes["created_at"] = notes["created_at"].fillna("").replace("", now)
        notes["updated_at"] = now
    path.parent.mkdir(parents=True, exist_ok=True)
    notes.to_csv(path, index=False)
    return path


def get_research_summary(df: pd.DataFrame | None = None) -> dict[str, Any]:
    """Return summary counts for dashboard and report display."""
    notes = load_research_notes() if df is None else _normalize_research_notes(df)
    if notes.empty:
        return {
            "total_notes": 0,
            "planned_ideas": 0,
            "backtest_required": 0,
            "harness_required": 0,
            "validated_ideas": 0,
            "pending_validation": 0,
            "related_model_counts": {},
        }

    implementation = notes["implementation_status"].fillna("").astype(str)
    validation = notes["validation_status"].fillna("").astype(str)
    related_model_counts = notes["related_model"].fillna("미분류").replace("", "미분류").value_counts().to_dict()
    return {
        "total_notes": int(len(notes)),
        "planned_ideas": int(implementation.isin(["idea", "planned"]).sum()),
        "backtest_required": int((validation == "backtest_required").sum()),
        "harness_required": int((validation == "harness_required").sum()),
        "validated_ideas": int((validation == "passed").sum()),
        "pending_validation": int(validation.isin(PENDING_VALIDATION_STATUSES).sum()),
        "related_model_counts": {str(key): int(value) for key, value in related_model_counts.items()},
    }


def filter_notes_by_status(df: pd.DataFrame, status: str) -> pd.DataFrame:
    """Filter notes by implementation or validation status."""
    notes = _normalize_research_notes(df)
    if notes.empty:
        return notes
    status_text = str(status)
    mask = (notes["implementation_status"].astype(str) == status_text) | (
        notes["validation_status"].astype(str) == status_text
    )
    return notes[mask].reset_index(drop=True)


def filter_notes_by_topic(df: pd.DataFrame, topic: str) -> pd.DataFrame:
    """Filter notes by topic text."""
    notes = _normalize_research_notes(df)
    if notes.empty or not topic:
        return notes
    return notes[notes["topic"].astype(str).str.contains(str(topic), case=False, na=False)].reset_index(drop=True)


def get_pending_validation_ideas(df: pd.DataFrame) -> pd.DataFrame:
    """Return ideas that require backtest or harness validation before use."""
    notes = _normalize_research_notes(df)
    if notes.empty:
        return notes
    validation = notes["validation_status"].fillna("").astype(str)
    implementation = notes["implementation_status"].fillna("").astype(str)
    mask = validation.isin(PENDING_VALIDATION_STATUSES) | implementation.isin(["idea", "planned", "in_backtest"])
    return notes[mask].reset_index(drop=True)


def get_prompt_candidates(df: pd.DataFrame) -> pd.DataFrame:
    """Return rows with prompt candidate text."""
    notes = _normalize_research_notes(df)
    if notes.empty:
        return notes
    prompt = notes["prompt_candidate"].fillna("").astype(str).str.strip()
    return notes[prompt != ""].reset_index(drop=True)


def get_mathematical_model_ideas(df: pd.DataFrame) -> pd.DataFrame:
    """Return rows with mathematical model idea text."""
    notes = _normalize_research_notes(df)
    if notes.empty:
        return notes
    model = notes["mathematical_model"].fillna("").astype(str).str.strip()
    return notes[model != ""].reset_index(drop=True)


def _normalize_research_notes(df: pd.DataFrame) -> pd.DataFrame:
    """Return notes with all expected columns and normalized status defaults."""
    result = df.copy()
    for column in RESEARCH_NOTE_COLUMNS:
        if column not in result.columns:
            result[column] = ""
    result = result[RESEARCH_NOTE_COLUMNS]
    if result.empty:
        return result
    result["source_type"] = result["source_type"].fillna("").replace("", "memo")
    result["implementation_status"] = result["implementation_status"].fillna("").replace("", "idea")
    result["validation_status"] = result["validation_status"].fillna("").replace("", "not_tested")
    return result.fillna("")


def _default_youtube_guide() -> str:
    """Return fallback Korean guide content if the docs file is missing."""
    return (
        "# 유튜브 소스 및 연구 메모 활용 가이드\n\n"
        "이 연구 메모 기능은 투자 추천 기능이 아니며, 외부 학습 자료에서 얻은 아이디어를 "
        "검증 가능한 형태로 정리하기 위한 보조 도구입니다.\n\n"
        "영상 다운로드, 전체 자막 무단 저장, 저작권 있는 장문 복사는 하지 않습니다. "
        "아이디어는 백테스트와 검증 하네스를 거치기 전에는 실제 매매 판단에 사용하지 않습니다.\n"
    )
