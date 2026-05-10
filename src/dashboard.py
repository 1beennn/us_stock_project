"""Streamlit dashboard for portfolio-ready analysis outputs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

try:
    from .config import (
        ALL_SCREENED_STOCKS_PATH,
        DAILY_REPORT_PATH,
        MODEL_PERFORMANCE_SUMMARY_PATH,
        POSITION_RECOMMENDATIONS_PATH,
        PROCESSED_DATA_DIR,
        SCORED_CANDIDATES_PATH,
    )
    from .display import (
        CANDIDATE_COLUMN_LABELS_KO,
        GRADE_DESCRIPTION_KO,
        POSITION_COLUMN_LABELS_KO,
        enrich_candidate_display,
        enrich_position_display,
        rename_columns_korean,
        translate_entry_status,
    )
    from .data_loader import CsvMarketDataLoader
    from .research_note_manager import (
        RESEARCH_NOTICE,
        get_mathematical_model_ideas,
        get_pending_validation_ideas,
        get_prompt_candidates,
        get_research_summary,
        load_research_notes,
    )
except ImportError:
    from config import (
        ALL_SCREENED_STOCKS_PATH,
        DAILY_REPORT_PATH,
        MODEL_PERFORMANCE_SUMMARY_PATH,
        POSITION_RECOMMENDATIONS_PATH,
        PROCESSED_DATA_DIR,
        SCORED_CANDIDATES_PATH,
    )
    from display import (
        CANDIDATE_COLUMN_LABELS_KO,
        GRADE_DESCRIPTION_KO,
        POSITION_COLUMN_LABELS_KO,
        enrich_candidate_display,
        enrich_position_display,
        rename_columns_korean,
        translate_entry_status,
    )
    from data_loader import CsvMarketDataLoader
    from research_note_manager import (
        RESEARCH_NOTICE,
        get_mathematical_model_ideas,
        get_pending_validation_ideas,
        get_prompt_candidates,
        get_research_summary,
        load_research_notes,
    )


VALIDATION_DIR = PROCESSED_DATA_DIR / "validation"
HARNESS_REPORT_PATH = VALIDATION_DIR / "harness_report.csv"
HARNESS_SUMMARY_PATH = VALIDATION_DIR / "harness_summary.json"

MISSING_FILE_MESSAGE = "결과 파일이 아직 생성되지 않았습니다. 먼저 python3 main.py를 실행해주세요."

CANDIDATE_DISPLAY_COLUMNS = [
    "symbol",
    "sector",
    "close",
    "score",
    "grade",
    "best_model",
    "model_score",
    "model_signal",
    "entry_candidate_price",
    "recommended_stop_loss",
    "take_profit_1",
    "take_profit_2",
    "risk_reward_ratio",
    "entry_status_ko",
    "risk_warning_ko",
]

MODEL_PERFORMANCE_COLUMNS = [
    "model_name",
    "total_trades",
    "win_rate",
    "average_return",
    "profit_factor",
    "expectancy",
    "max_drawdown",
    "average_r_multiple",
    "sharpe_ratio",
    "sortino_ratio",
    "pass_fail_status",
    "notes",
]

POSITION_DISPLAY_COLUMNS = [
    "symbol",
    "entry_price",
    "current_price",
    "quantity",
    "unrealized_return_pct",
    "add_position_status_ko",
    "recommended_add_size_pct",
    "new_average_price_estimate",
    "risk_after_add_position",
    "add_position_block_reason",
]

RISK_DISPLAY_COLUMNS = [
    "symbol",
    "risk_warning_ko",
    "entry_status_ko",
    "score",
    "risk_reward_ratio",
    "spread_pct",
    "exclude_reason",
]

RESEARCH_DISPLAY_COLUMNS = [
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

RESEARCH_COLUMN_LABELS_KO = {
    "source_id": "소스 ID",
    "source_type": "소스 유형",
    "video_title": "영상/자료 제목",
    "channel_name": "채널/저자",
    "video_url": "자료 URL",
    "watched_date": "학습일",
    "topic": "주제",
    "key_idea": "핵심 아이디어",
    "mathematical_model": "수학적 모델 아이디어",
    "trading_rule_candidate": "전략 규칙 후보",
    "prompt_candidate": "프롬프트 후보",
    "risk_note": "리스크 메모",
    "implementation_status": "구현 상태",
    "validation_status": "검증 상태",
    "related_model": "관련 모델",
    "created_at": "생성일",
    "updated_at": "수정일",
}


def load_csv(path: Path) -> pd.DataFrame:
    """Load a CSV file without interrupting the dashboard on missing or invalid files."""
    if not path.exists():
        return pd.DataFrame()
    try:
        return pd.read_csv(path)
    except Exception as exc:
        st.warning(f"{path.name} 파일을 읽을 수 없습니다: {exc}")
        return pd.DataFrame()


def load_json(path: Path) -> dict[str, Any]:
    """Load a JSON file for KPI and validation summaries."""
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        st.warning(f"{path.name} 파일을 읽을 수 없습니다: {exc}")
        return {}


def render_dashboard() -> None:
    """Render the Streamlit dashboard with analysis, risk, and validation tabs."""
    st.set_page_config(page_title="해외주식 단기매매 의사결정 지원 시스템", layout="wide")
    st.title("해외주식 단기매매 의사결정 지원 시스템")
    st.write(
        "이 시스템은 자동매매가 아닌 해외주식 단기매매 후보 종목, 진입가, 손절가, 익절가, "
        "추가 진입 가능성, 모델 성과, 리스크 경고를 제공하는 데이터 기반 의사결정 보조 도구입니다."
    )
    st.caption(
        "본 시스템은 투자 권유 또는 수익 보장을 목적으로 하지 않습니다. "
        "모든 투자 판단과 책임은 사용자 본인에게 있습니다."
    )
    st.info(f"현재 데이터 소스: {CsvMarketDataLoader().get_price_data_source_label()}")

    scored = enrich_candidate_display(load_csv(SCORED_CANDIDATES_PATH))
    all_screened = enrich_candidate_display(load_csv(ALL_SCREENED_STOCKS_PATH))
    positions = enrich_position_display(load_csv(POSITION_RECOMMENDATIONS_PATH))
    model_performance = load_csv(MODEL_PERFORMANCE_SUMMARY_PATH)
    harness_report = load_csv(HARNESS_REPORT_PATH)
    harness_summary = load_json(HARNESS_SUMMARY_PATH)
    research_notes = load_research_notes()

    _render_kpis(scored, all_screened, positions, harness_summary)

    tabs = st.tabs(
        [
            "시장 요약",
            "후보 종목",
            "전략 모델 성과",
            "포지션 관리",
            "리스크 경고",
            "검증 하네스 결과",
            "리포트 다운로드",
            "연구 메모",
        ]
    )

    with tabs[0]:
        _render_market_summary(scored, all_screened)
    with tabs[1]:
        _render_candidates_tab(scored, all_screened)
    with tabs[2]:
        _render_model_performance_tab(model_performance)
    with tabs[3]:
        _render_position_tab(positions)
    with tabs[4]:
        _render_risk_tab(scored, all_screened, harness_report)
    with tabs[5]:
        _render_harness_tab(harness_report, harness_summary)
    with tabs[6]:
        _render_download_tab()
    with tabs[7]:
        _render_research_tab(research_notes)


def _render_kpis(
    scored: pd.DataFrame,
    all_screened: pd.DataFrame,
    positions: pd.DataFrame,
    harness_summary: dict[str, Any],
) -> None:
    """Render top-level KPI cards."""
    total_count = len(all_screened) if not all_screened.empty else 0
    passed_count = _count_true(all_screened, "passed_filter")
    grade_counts = scored.get("grade", pd.Series(dtype=str)).fillna("").value_counts()
    risk_count = _risk_rows(scored, all_screened).shape[0]
    add_count = int((positions.get("add_position_status", pd.Series(dtype=str)) == "add_position_possible").sum())
    updated_at = harness_summary.get("created_at") or _latest_mtime(
        [
            SCORED_CANDIDATES_PATH,
            ALL_SCREENED_STOCKS_PATH,
            POSITION_RECOMMENDATIONS_PATH,
            MODEL_PERFORMANCE_SUMMARY_PATH,
            HARNESS_SUMMARY_PATH,
        ]
    )

    cols = st.columns(7)
    cols[0].metric("전체 분석 종목 수", total_count)
    cols[1].metric("필터 통과 종목 수", passed_count)
    cols[2].metric("A등급 후보 수", int(grade_counts.get("A", 0)))
    cols[3].metric("B등급 후보 수", int(grade_counts.get("B", 0)))
    cols[4].metric("리스크 경고 종목 수", risk_count)
    cols[5].metric("추가 진입 가능 포지션 수", add_count)
    cols[6].metric("마지막 데이터 갱신 시각", str(updated_at)[:19] if updated_at else "파일 없음")


def _render_market_summary(scored: pd.DataFrame, all_screened: pd.DataFrame) -> None:
    """Render universe and candidate summary charts."""
    st.subheader("시장 요약")
    if _empty_notice(scored, SCORED_CANDIDATES_PATH) and _empty_notice(all_screened, ALL_SCREENED_STOCKS_PATH):
        return

    summary_cols = st.columns(3)
    summary_cols[0].metric("전체 universe 종목 수", len(all_screened))
    summary_cols[1].metric("후보 종목 수", len(scored))
    summary_cols[2].metric("제외 종목 수", _excluded_rows(all_screened).shape[0])

    chart_cols = st.columns(2)
    with chart_cols[0]:
        _bar_chart(scored, "symbol", "score", "후보 종목별 점수", "티커", "점수", top_n=10)
        _count_chart(scored, "sector", "섹터별 후보 종목 수", "섹터", "종목 수")
    with chart_cols[1]:
        _count_chart(scored, "grade", "등급별 후보 종목 수", "등급", "종목 수")
        _count_chart(scored, "entry_status_ko", "진입 상태별 종목 수", "진입 상태", "종목 수")
        _count_chart(scored, "best_model", "최고 전략 모델별 종목 수", "전략 모델", "종목 수")


def _render_candidates_tab(scored: pd.DataFrame, all_screened: pd.DataFrame) -> None:
    """Render candidate filters, tables, and charts."""
    st.subheader("후보 종목")
    if _empty_notice(scored, SCORED_CANDIDATES_PATH):
        return

    filtered = _candidate_filters(scored)
    top10 = _sort_by_score(filtered).head(10)
    excluded = _excluded_rows(all_screened)

    sub_tabs = st.tabs(["TOP 10 후보 보기", "전체 후보 보기", "제외 종목 보기"])
    with sub_tabs[0]:
        _render_dataframe(top10, CANDIDATE_DISPLAY_COLUMNS, CANDIDATE_COLUMN_LABELS_KO)
    with sub_tabs[1]:
        _render_dataframe(filtered, CANDIDATE_DISPLAY_COLUMNS, CANDIDATE_COLUMN_LABELS_KO)
    with sub_tabs[2]:
        if excluded.empty:
            st.info("제외 종목 데이터가 없습니다.")
        else:
            _render_dataframe(
                excluded,
                ["symbol", "sector", "close", "score", "grade", "entry_status_ko", "risk_warning_ko", "exclude_reason"],
                CANDIDATE_COLUMN_LABELS_KO,
            )

    chart_cols = st.columns(2)
    with chart_cols[0]:
        _bar_chart(filtered, "symbol", "score", "후보 종목별 점수", "티커", "점수", top_n=10)
        _count_chart(filtered, "sector", "섹터별 후보 종목 수", "섹터", "종목 수")
    with chart_cols[1]:
        _count_chart(filtered, "grade", "등급별 후보 종목 수", "등급", "종목 수")
        _count_chart(filtered, "entry_status_ko", "진입 상태별 종목 수", "진입 상태", "종목 수")
        _count_chart(filtered, "best_model", "최고 전략 모델별 종목 수", "전략 모델", "종목 수")


def _render_model_performance_tab(model_performance: pd.DataFrame) -> None:
    """Render strategy model performance table and interpretation."""
    st.subheader("전략 모델 성과")
    st.info(
        "Profit Factor가 1보다 크면 총이익이 총손실보다 크다는 의미입니다. "
        "Expectancy가 양수이면 거래당 기대값이 양수라는 의미입니다. "
        "단, 샘플 데이터 기반 결과는 실제 수익성을 보장하지 않습니다."
    )
    if _empty_notice(model_performance, MODEL_PERFORMANCE_SUMMARY_PATH):
        return

    _render_dataframe(model_performance, MODEL_PERFORMANCE_COLUMNS, {})
    chart_cols = st.columns(3)
    with chart_cols[0]:
        _bar_chart(model_performance, "model_name", "profit_factor", "모델별 Profit Factor", "모델", "Profit Factor")
    with chart_cols[1]:
        _bar_chart(model_performance, "model_name", "expectancy", "모델별 Expectancy", "모델", "Expectancy")
    with chart_cols[2]:
        _bar_chart(model_performance, "model_name", "win_rate", "모델별 Win Rate", "모델", "Win Rate")

    st.subheader("pass_fail_status별 요약")
    _count_chart(model_performance, "pass_fail_status", "모델 상태별 수", "상태", "모델 수")


def _render_position_tab(positions: pd.DataFrame) -> None:
    """Render current position management analysis."""
    st.subheader("포지션 관리")
    st.caption(
        "손실 구간에서의 무계획적인 추가 매수는 금지하며, 본 시스템은 수익 구간에서의 제한적 "
        "비중 조절 가능성만 참고 정보로 제공합니다."
    )
    if _empty_notice(positions, POSITION_RECOMMENDATIONS_PATH):
        return

    _render_dataframe(positions, POSITION_DISPLAY_COLUMNS, POSITION_COLUMN_LABELS_KO)
    chart_cols = st.columns(2)
    with chart_cols[0]:
        _bar_chart(
            positions,
            "symbol",
            "unrealized_return_pct",
            "포지션별 미실현 수익률",
            "티커",
            "미실현 수익률(%)",
        )
    with chart_cols[1]:
        _count_chart(
            positions,
            "add_position_status_ko",
            "추가 진입 가능 상태별 포지션 수",
            "추가 진입 상태",
            "포지션 수",
        )


def _render_risk_tab(scored: pd.DataFrame, all_screened: pd.DataFrame, harness_report: pd.DataFrame) -> None:
    """Render risk warning rows and harness warning/fail snippets."""
    st.subheader("리스크 경고")
    st.write("표시 리스크: 스프레드 과도, 손익비 부족, 점수 낮음, 과열 갭, 악재 뉴스, 하네스 warning/fail, 데이터 품질 문제")

    risk_df = _risk_rows(scored, all_screened)
    if risk_df.empty:
        st.info("리스크 경고 종목이 없습니다.")
    else:
        _render_dataframe(risk_df, RISK_DISPLAY_COLUMNS, CANDIDATE_COLUMN_LABELS_KO)

    st.subheader("하네스 warning/fail")
    if harness_report.empty:
        st.info("검증 하네스 결과 파일이 아직 생성되지 않았습니다. 먼저 python3 -m src.validation_harness를 실행해주세요.")
        return
    status = harness_report.get("status", pd.Series(dtype=str)).astype(str).str.lower()
    issues = harness_report[status.isin(["warning", "fail"])]
    if issues.empty:
        st.info("하네스 warning/fail 항목이 없습니다.")
    else:
        st.dataframe(issues, use_container_width=True, hide_index=True)


def _render_harness_tab(harness_report: pd.DataFrame, harness_summary: dict[str, Any]) -> None:
    """Render validation harness summary and detailed results."""
    st.subheader("검증 하네스 결과")
    st.caption("검증 하네스는 시스템 오류와 데이터 이상을 줄이기 위한 안정성 검증 도구이며, 투자 수익을 보장하지 않습니다.")

    if not harness_summary:
        st.info("검증 하네스 요약 파일이 아직 생성되지 않았습니다. 먼저 python3 -m src.validation_harness를 실행해주세요.")
    cols = st.columns(5)
    cols[0].metric("전체 검증 항목 수", harness_summary.get("total_checks", 0))
    cols[1].metric("pass 수", harness_summary.get("pass", 0))
    cols[2].metric("warning 수", harness_summary.get("warning", 0))
    cols[3].metric("fail 수", harness_summary.get("fail", 0))
    severity_counts = harness_summary.get("severity_counts", {}) if isinstance(harness_summary, dict) else {}
    cols[4].metric("critical fail 수", severity_counts.get("critical", 0))

    if harness_report.empty:
        st.info("검증 하네스 결과 파일이 아직 생성되지 않았습니다. 먼저 python3 -m src.validation_harness를 실행해주세요.")
        return

    chart_cols = st.columns(2)
    with chart_cols[0]:
        _count_chart(harness_report, "status", "status별 검증 결과 수", "상태", "검증 수")
    with chart_cols[1]:
        status = harness_report.get("status", pd.Series(dtype=str)).astype(str).str.lower()
        _count_chart(
            harness_report[status.isin(["warning", "fail"])],
            "category",
            "category별 warning/fail 수",
            "카테고리",
            "검증 수",
        )

    show_issues_only = st.checkbox("fail 또는 warning만 보기", value=False)
    table = harness_report
    if show_issues_only:
        status = table.get("status", pd.Series(dtype=str)).astype(str).str.lower()
        table = table[status.isin(["warning", "fail"])]
    st.dataframe(table, use_container_width=True, hide_index=True)


def _render_download_tab() -> None:
    """Render download buttons for generated report artifacts."""
    st.subheader("리포트 다운로드")
    files = [
        (DAILY_REPORT_PATH, "daily_market_report.pdf", "application/pdf"),
        (SCORED_CANDIDATES_PATH, "scored_candidates.csv", "text/csv"),
        (ALL_SCREENED_STOCKS_PATH, "all_screened_stocks.csv", "text/csv"),
        (POSITION_RECOMMENDATIONS_PATH, "position_recommendations.csv", "text/csv"),
        (MODEL_PERFORMANCE_SUMMARY_PATH, "model_performance_summary.csv", "text/csv"),
        (HARNESS_REPORT_PATH, "harness_report.csv", "text/csv"),
        (HARNESS_SUMMARY_PATH, "harness_summary.json", "application/json"),
    ]
    for path, file_name, mime in files:
        if not path.exists():
            st.info(f"{file_name}: {MISSING_FILE_MESSAGE}")
            continue
        try:
            st.download_button(
                label=f"{file_name} 다운로드",
                data=path.read_bytes(),
                file_name=file_name,
                mime=mime,
            )
        except Exception as exc:
            st.warning(f"{file_name} 다운로드 버튼을 생성할 수 없습니다: {exc}")


def _render_research_tab(notes: pd.DataFrame) -> None:
    """Render research notes for strategy study and validation preparation."""
    st.subheader("연구 메모")
    st.caption(RESEARCH_NOTICE)
    summary = get_research_summary(notes)
    cols = st.columns(5)
    cols[0].metric("등록된 연구 메모 수", summary.get("total_notes", 0))
    cols[1].metric("구현 대기 아이디어 수", summary.get("planned_ideas", 0))
    cols[2].metric("백테스트 필요 아이디어 수", summary.get("backtest_required", 0))
    cols[3].metric("하네스 검증 필요 아이디어 수", summary.get("harness_required", 0))
    cols[4].metric("검증 완료 아이디어 수", summary.get("validated_ideas", 0))

    if notes.empty:
        st.info("등록된 연구 메모가 없습니다. data/research/youtube_notes_template.csv에 사용자가 직접 정리한 요약과 아이디어를 입력해주세요.")
        return

    filtered = _research_filters(notes)
    st.subheader("연구 메모 테이블")
    _render_dataframe(filtered, RESEARCH_DISPLAY_COLUMNS, RESEARCH_COLUMN_LABELS_KO)

    pending = get_pending_validation_ideas(filtered)
    prompts = get_prompt_candidates(filtered)
    model_ideas = get_mathematical_model_ideas(filtered)

    sub_tabs = st.tabs(["검증 필요 아이디어", "프롬프트 후보", "수학적 모델 아이디어"])
    with sub_tabs[0]:
        _render_dataframe(
            pending,
            ["source_id", "topic", "key_idea", "implementation_status", "validation_status", "related_model", "risk_note"],
            RESEARCH_COLUMN_LABELS_KO,
        )
    with sub_tabs[1]:
        _render_dataframe(
            prompts,
            ["source_id", "topic", "prompt_candidate", "validation_status", "related_model"],
            RESEARCH_COLUMN_LABELS_KO,
        )
    with sub_tabs[2]:
        _render_dataframe(
            model_ideas,
            ["source_id", "topic", "mathematical_model", "validation_status", "related_model"],
            RESEARCH_COLUMN_LABELS_KO,
        )


def _research_filters(notes: pd.DataFrame) -> pd.DataFrame:
    """Apply research note filters."""
    filtered = notes.copy()
    filter_cols = st.columns(5)
    for column, label, container in [
        ("source_type", "source_type", filter_cols[0]),
        ("topic", "topic", filter_cols[1]),
        ("implementation_status", "implementation_status", filter_cols[2]),
        ("validation_status", "validation_status", filter_cols[3]),
        ("related_model", "related_model", filter_cols[4]),
    ]:
        if column not in filtered.columns:
            continue
        options = sorted([value for value in filtered[column].fillna("").astype(str).unique().tolist() if value])
        with container:
            selected = st.multiselect(f"{label} 필터", options=options, default=options)
        if selected:
            filtered = filtered[filtered[column].astype(str).isin(selected)]
    return filtered.reset_index(drop=True)


def _candidate_filters(candidates: pd.DataFrame) -> pd.DataFrame:
    """Apply candidate tab filters."""
    filtered = candidates.copy()
    filter_cols = st.columns(4)

    with filter_cols[0]:
        grade_options = sorted(filtered.get("grade", pd.Series(dtype=str)).dropna().unique().tolist())
        selected_grades = st.multiselect(
            "A/B/C 등급 필터",
            options=grade_options,
            default=grade_options,
            format_func=lambda value: f"{value} - {GRADE_DESCRIPTION_KO.get(str(value), str(value))}",
        )
        if selected_grades:
            filtered = filtered[filtered["grade"].isin(selected_grades)]

        status_options = sorted(filtered.get("entry_status", pd.Series(dtype=str)).dropna().unique().tolist())
        selected_statuses = st.multiselect(
            "entry_status 필터",
            options=status_options,
            default=status_options,
            format_func=translate_entry_status,
        )
        if selected_statuses:
            filtered = filtered[filtered["entry_status"].isin(selected_statuses)]

    with filter_cols[1]:
        risk_choice = st.selectbox("risk_warning 여부 필터", ["전체", "경고 있음", "경고 없음"])
        if risk_choice == "경고 있음":
            filtered = filtered[_has_risk_warning(filtered)]
        elif risk_choice == "경고 없음":
            filtered = filtered[~_has_risk_warning(filtered)]

        model_options = sorted(filtered.get("best_model", pd.Series(dtype=str)).dropna().unique().tolist())
        selected_models = st.multiselect("best_model 필터", options=model_options, default=model_options)
        if selected_models:
            filtered = filtered[filtered["best_model"].isin(selected_models)]

    with filter_cols[2]:
        sector_options = sorted(filtered.get("sector", pd.Series(dtype=str)).dropna().unique().tolist())
        selected_sectors = st.multiselect("섹터 필터", options=sector_options, default=sector_options)
        if selected_sectors:
            filtered = filtered[filtered["sector"].isin(selected_sectors)]

        score_series = pd.to_numeric(filtered.get("score", pd.Series(dtype=float)), errors="coerce").fillna(0)
        max_score = int(max(100, score_series.max() if not score_series.empty else 100))
        min_score = st.slider("최소 score", min_value=0, max_value=max_score, value=0, step=5)
        filtered = filtered[pd.to_numeric(filtered.get("score", 0), errors="coerce").fillna(0) >= min_score]

    with filter_cols[3]:
        query = st.text_input("티커 검색").strip().upper()
        if query and "symbol" in filtered.columns:
            filtered = filtered[filtered["symbol"].astype(str).str.upper().str.contains(query, na=False)]

    return filtered.reset_index(drop=True)


def _bar_chart(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    title: str,
    x_label: str,
    y_label: str,
    top_n: int | None = None,
) -> None:
    """Render a matplotlib bar chart with Korean labels."""
    if df.empty or x_col not in df.columns or y_col not in df.columns:
        st.info(f"{title}: 표시할 데이터가 없습니다.")
        return
    try:
        import matplotlib.pyplot as plt

        chart_df = df[[x_col, y_col]].copy()
        chart_df[y_col] = pd.to_numeric(chart_df[y_col], errors="coerce")
        chart_df = chart_df.dropna(subset=[x_col, y_col]).sort_values(y_col, ascending=False)
        if top_n:
            chart_df = chart_df.head(top_n)
        if chart_df.empty:
            st.info(f"{title}: 표시할 데이터가 없습니다.")
            return

        fig, ax = plt.subplots(figsize=(8, 4))
        ax.bar(chart_df[x_col].astype(str), chart_df[y_col])
        ax.set_title(title)
        ax.set_xlabel(x_label)
        ax.set_ylabel(y_label)
        ax.tick_params(axis="x", rotation=35)
        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)
    except Exception as exc:
        st.warning(f"{title} 차트를 생성할 수 없습니다: {exc}")


def _count_chart(df: pd.DataFrame, column: str, title: str, x_label: str, y_label: str) -> None:
    """Render a count chart for a categorical column."""
    if df.empty or column not in df.columns:
        st.info(f"{title}: 표시할 데이터가 없습니다.")
        return
    try:
        import matplotlib.pyplot as plt

        counts = df[column].fillna("미분류").astype(str).value_counts()
        if counts.empty:
            st.info(f"{title}: 표시할 데이터가 없습니다.")
            return
        fig, ax = plt.subplots(figsize=(8, 4))
        ax.bar(counts.index, counts.values)
        ax.set_title(title)
        ax.set_xlabel(x_label)
        ax.set_ylabel(y_label)
        ax.tick_params(axis="x", rotation=35)
        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)
    except Exception as exc:
        st.warning(f"{title} 차트를 생성할 수 없습니다: {exc}")


def _render_dataframe(df: pd.DataFrame, columns: list[str], label_map: dict[str, str]) -> None:
    """Render a DataFrame after adding missing columns and Korean display labels."""
    if df.empty:
        st.info("표시할 데이터가 없습니다.")
        return
    st.dataframe(rename_columns_korean(_select_columns(df, columns), label_map), use_container_width=True, hide_index=True)


def _select_columns(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Select available columns while preserving requested display order."""
    result = df.copy()
    for column in columns:
        if column not in result.columns:
            result[column] = ""
    return result[columns]


def _empty_notice(df: pd.DataFrame, path: Path) -> bool:
    """Display a Korean notice for missing or empty result files."""
    if not path.exists():
        st.info(MISSING_FILE_MESSAGE)
        return True
    if df.empty:
        st.info(f"{path.name} 파일이 비어 있어 표시할 데이터가 없습니다.")
        return True
    return False


def _sort_by_score(df: pd.DataFrame) -> pd.DataFrame:
    """Return candidates sorted by score descending."""
    if df.empty or "score" not in df.columns:
        return df
    result = df.copy()
    result["_score_numeric"] = pd.to_numeric(result["score"], errors="coerce").fillna(0)
    result = result.sort_values("_score_numeric", ascending=False).drop(columns=["_score_numeric"])
    return result.reset_index(drop=True)


def _risk_rows(scored: pd.DataFrame, all_screened: pd.DataFrame) -> pd.DataFrame:
    """Return rows with explicit risk warnings or exclusion reasons."""
    frames = []
    if not scored.empty:
        frames.append(scored[_has_risk_warning(scored)])
    if not all_screened.empty:
        excluded_or_risky = all_screened[_has_risk_warning(all_screened) | _has_exclude_reason(all_screened)]
        frames.append(excluded_or_risky)
    if not frames:
        return pd.DataFrame()
    combined = pd.concat(frames, ignore_index=True, sort=False)
    if "symbol" in combined.columns:
        combined = combined.drop_duplicates(subset=["symbol"], keep="first")
    return enrich_candidate_display(combined).reset_index(drop=True)


def _excluded_rows(all_screened: pd.DataFrame) -> pd.DataFrame:
    """Return universe rows excluded by filtering rules."""
    if all_screened.empty:
        return pd.DataFrame()
    excluded = all_screened.copy()
    if "passed_filter" in excluded.columns:
        excluded = excluded[~excluded["passed_filter"].astype(str).str.lower().isin(["true", "1", "yes"])]
    if excluded.empty and "exclude_reason" in all_screened.columns:
        excluded = all_screened[_has_exclude_reason(all_screened)]
    return enrich_candidate_display(excluded).reset_index(drop=True)


def _has_risk_warning(df: pd.DataFrame) -> pd.Series:
    """Return a boolean mask for rows with non-empty risk warnings."""
    if "risk_warning" not in df.columns:
        return pd.Series(False, index=df.index)
    risk = df["risk_warning"].fillna("").astype(str).str.strip().str.lower()
    return (risk != "") & (risk != "none") & (risk != "nan")


def _has_exclude_reason(df: pd.DataFrame) -> pd.Series:
    """Return a boolean mask for rows with exclusion reasons."""
    if "exclude_reason" not in df.columns:
        return pd.Series(False, index=df.index)
    reason = df["exclude_reason"].fillna("").astype(str).str.strip().str.lower()
    return (reason != "") & (reason != "nan")


def _count_true(df: pd.DataFrame, column: str) -> int:
    """Count bool-like true values in a DataFrame column."""
    if df.empty or column not in df.columns:
        return 0
    return int(df[column].astype(str).str.lower().isin(["true", "1", "yes"]).sum())


def _latest_mtime(paths: list[Path]) -> str:
    """Return the latest modification time among existing result files."""
    existing = [path for path in paths if path.exists()]
    if not existing:
        return ""
    latest = max(path.stat().st_mtime for path in existing)
    return pd.to_datetime(latest, unit="s").strftime("%Y-%m-%d %H:%M:%S")


if __name__ == "__main__":
    render_dashboard()
