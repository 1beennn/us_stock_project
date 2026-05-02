"""Streamlit dashboard for the MVP outputs."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

try:
    from .config import DAILY_REPORT_PATH, POSITION_RECOMMENDATIONS_PATH, SCORED_CANDIDATES_PATH
    from .display import (
        CANDIDATE_COLUMN_LABELS_KO,
        POSITION_COLUMN_LABELS_KO,
        enrich_candidate_display,
        enrich_position_display,
        rename_columns_korean,
        translate_add_position_status,
        translate_entry_status,
        translate_grade,
    )
except ImportError:
    from config import DAILY_REPORT_PATH, POSITION_RECOMMENDATIONS_PATH, SCORED_CANDIDATES_PATH
    from display import (
        CANDIDATE_COLUMN_LABELS_KO,
        POSITION_COLUMN_LABELS_KO,
        enrich_candidate_display,
        enrich_position_display,
        rename_columns_korean,
        translate_add_position_status,
        translate_entry_status,
        translate_grade,
    )


def load_csv(path: Path) -> pd.DataFrame:
    """Load CSV safely for the dashboard."""
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def render_dashboard() -> None:
    """Render the Streamlit dashboard."""
    st.set_page_config(page_title="해외주식 단기매매 의사결정 지원 시스템", layout="wide")
    st.title("해외주식 단기매매 의사결정 지원 시스템")
    st.caption(
        "이 시스템은 자동매매가 아닌 단기매매 후보 종목과 리스크 정보를 제공하는 "
        "의사결정 보조 도구입니다."
    )

    candidates = enrich_candidate_display(load_csv(SCORED_CANDIDATES_PATH))
    positions = enrich_position_display(load_csv(POSITION_RECOMMENDATIONS_PATH))

    filtered_candidates = _filter_candidates(candidates)
    filtered_positions = _filter_positions(positions)

    risk_count = 0
    if not filtered_candidates.empty and "risk_warning" in filtered_candidates.columns:
        risk_count = int((filtered_candidates["risk_warning"].fillna("none") != "none").sum())
    add_count = 0
    if not filtered_positions.empty and "add_position_status" in filtered_positions.columns:
        add_count = int((filtered_positions["add_position_status"] == "add_position_possible").sum())

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("후보 종목 수", len(filtered_candidates))
    col2.metric("A등급 후보 수", int((filtered_candidates.get("grade", pd.Series(dtype=str)) == "A").sum()))
    col3.metric("리스크 경고 종목 수", risk_count)
    col4.metric("추가 진입 가능 포지션 수", add_count)

    st.subheader("단기매매 후보 종목")
    candidate_cols = [
        "symbol",
        "close",
        "score",
        "grade",
        "grade_description_ko",
        "entry_candidate_price",
        "recommended_stop_loss",
        "take_profit_1",
        "take_profit_2",
        "risk_reward_ratio",
        "entry_status_ko",
        "risk_warning_ko",
    ]
    st.dataframe(
        rename_columns_korean(_select_columns(filtered_candidates, candidate_cols), CANDIDATE_COLUMN_LABELS_KO),
        use_container_width=True,
        hide_index=True,
    )

    st.subheader("포지션 관리")
    position_cols = [
        "symbol",
        "entry_price",
        "current_price",
        "unrealized_return_pct",
        "add_position_score",
        "add_position_status_ko",
        "recommended_add_size_pct",
        "exit_warning_ko",
    ]
    st.dataframe(
        rename_columns_korean(_select_columns(filtered_positions, position_cols), POSITION_COLUMN_LABELS_KO),
        use_container_width=True,
        hide_index=True,
    )

    st.subheader("뉴스 및 리스크 요약")
    if not filtered_candidates.empty:
        news_cols = ["symbol", "main_news_headline", "risk_news_headline", "risk_warning_ko"]
        st.dataframe(
            rename_columns_korean(_select_columns(filtered_candidates, news_cols), CANDIDATE_COLUMN_LABELS_KO),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("먼저 `python main.py`를 실행해 결과 파일을 생성하세요.")

    st.subheader("PDF 리포트")
    if DAILY_REPORT_PATH.exists():
        with DAILY_REPORT_PATH.open("rb") as file:
            st.download_button(
                "PDF 리포트 다운로드",
                data=file,
                file_name="daily_market_report.pdf",
                mime="application/pdf",
            )
    else:
        st.warning("PDF 리포트가 아직 생성되지 않았습니다. `python main.py`를 실행하세요.")


def _filter_candidates(candidates: pd.DataFrame) -> pd.DataFrame:
    """Apply sidebar filters to candidate data."""
    if candidates.empty:
        st.sidebar.header("필터")
        st.sidebar.info("후보 종목 데이터가 없습니다.")
        return candidates

    st.sidebar.header("필터")
    score_col = "score" if "score" in candidates.columns else "total_score"
    min_score = st.sidebar.slider("최소 점수", min_value=0, max_value=100, value=0, step=5)
    filtered = candidates[pd.to_numeric(candidates.get(score_col, 0), errors="coerce").fillna(0) >= min_score]

    grade_options = sorted(filtered["grade"].dropna().unique().tolist()) if "grade" in filtered.columns else []
    selected_grades = st.sidebar.multiselect(
        "등급",
        options=grade_options,
        default=grade_options,
        format_func=lambda grade: f"{grade} - {translate_grade(grade)}",
    )
    if selected_grades:
        filtered = filtered[filtered["grade"].isin(selected_grades)]

    status_options = (
        sorted(filtered["entry_status"].dropna().unique().tolist()) if "entry_status" in filtered.columns else []
    )
    selected_statuses = st.sidebar.multiselect(
        "진입 상태",
        options=status_options,
        default=status_options,
        format_func=translate_entry_status,
    )
    if selected_statuses:
        filtered = filtered[filtered["entry_status"].isin(selected_statuses)]

    if "trade_allowed" in filtered.columns and st.sidebar.checkbox("검토 가능 후보만 보기", value=False):
        filtered = filtered[filtered["trade_allowed"].astype(str).str.lower().isin(["true", "1", "yes"])]

    if "risk_warning" in filtered.columns and st.sidebar.checkbox("리스크 경고 종목 제외", value=False):
        filtered = filtered[filtered["risk_warning"].fillna("none") == "none"]

    return filtered.reset_index(drop=True)


def _filter_positions(positions: pd.DataFrame) -> pd.DataFrame:
    """Apply sidebar filters to position data."""
    if positions.empty or "add_position_status" not in positions.columns:
        return positions

    status_options = sorted(positions["add_position_status"].dropna().unique().tolist())
    selected_statuses = st.sidebar.multiselect(
        "추가 진입 판단",
        options=status_options,
        default=status_options,
        format_func=translate_add_position_status,
    )
    if selected_statuses:
        positions = positions[positions["add_position_status"].isin(selected_statuses)]
    return positions.reset_index(drop=True)


def _select_columns(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Select available columns while preserving dashboard order."""
    if df.empty:
        return pd.DataFrame(columns=columns)
    result = df.copy()
    for col in columns:
        if col not in result.columns:
            result[col] = ""
    return result[columns]


if __name__ == "__main__":
    render_dashboard()

