"""Minimal validation harness for generated project outputs.

This module is intentionally read-only with respect to trading behavior. It
does not place orders, call broker APIs, or start automated trading.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.config import (
    ALL_SCREENED_STOCKS_PATH,
    DAILY_REPORT_PATH,
    MODEL_PERFORMANCE_SUMMARY_PATH,
    POSITION_RECOMMENDATIONS_PATH,
    PROCESSED_DATA_DIR,
    REAL_PRICES_PATH,
    SAMPLE_NEWS_PATH,
    SAMPLE_POSITIONS_PATH,
    SAMPLE_PRICES_PATH,
    SCORED_CANDIDATES_PATH,
)
from src.data_loader import PRICE_COLUMNS
from src.research_note_manager import (
    ALLOWED_IMPLEMENTATION_STATUSES,
    ALLOWED_VALIDATION_STATUSES,
    PROMPT_LIBRARY_PATH,
    RESEARCH_NOTE_COLUMNS,
    YOUTUBE_GUIDE_PATH,
    YOUTUBE_NOTES_PATH,
    ensure_research_files,
)


VALIDATION_DIR = PROCESSED_DATA_DIR / "validation"
HARNESS_REPORT_PATH = VALIDATION_DIR / "harness_report.csv"
HARNESS_SUMMARY_PATH = VALIDATION_DIR / "harness_summary.json"

NAN_WARNING_RATIO = 0.2
PRICE_COLUMNS = ["open", "high", "low", "close", "bid", "ask"]
VOLUME_COLUMNS = ["volume", "pre_market_volume"]
ENTRY_ALLOWED_STATUSES = {"entry_possible", "wait_for_breakout", "wait_for_pullback"}
WAIT_OR_AVOID_STATUSES = {"avoid", "wait", "wait_for_breakout", "wait_for_pullback"}
ADD_ALLOWED_STATUSES = {"add_position_possible", "small_add_position_only"}
SERIOUS_RISK_KEYWORDS = [
    "critical",
    "severe",
    "high risk",
    "bankruptcy",
    "delisting",
    "investigation",
    "dilution",
    "halt",
    "avoid",
    "prohibited",
]

REQUIRED_FILES = [
    SAMPLE_PRICES_PATH,
    SAMPLE_NEWS_PATH,
    SAMPLE_POSITIONS_PATH,
    SCORED_CANDIDATES_PATH,
    ALL_SCREENED_STOCKS_PATH,
    POSITION_RECOMMENDATIONS_PATH,
    MODEL_PERFORMANCE_SUMMARY_PATH,
    DAILY_REPORT_PATH,
]

CSV_COLUMN_REQUIREMENTS = {
    SCORED_CANDIDATES_PATH: [
        "symbol",
        "score",
        "grade",
        "entry_candidate_price",
        "recommended_stop_loss",
        "take_profit_1",
        "take_profit_2",
        "risk_reward_ratio",
        "entry_status",
        "risk_warning",
        "best_model",
        "model_score",
        "model_signal",
    ],
    ALL_SCREENED_STOCKS_PATH: [
        "symbol",
        "sector",
        "close",
        "dollar_volume",
        "rvol",
        "spread_pct",
        "passed_filter",
        "exclude_reason",
        "score",
        "grade",
        "risk_warning",
        "entry_status",
    ],
    POSITION_RECOMMENDATIONS_PATH: [
        "symbol",
        "entry_price",
        "current_price",
        "quantity",
        "add_position_status",
        "recommended_add_size_pct",
    ],
    MODEL_PERFORMANCE_SUMMARY_PATH: [
        "model_name",
        "total_trades",
        "win_rate",
        "profit_factor",
        "expectancy",
        "max_drawdown",
        "pass_fail_status",
    ],
}

DATA_QUALITY_CSVS = [
    SAMPLE_PRICES_PATH,
    SAMPLE_NEWS_PATH,
    SAMPLE_POSITIONS_PATH,
    SCORED_CANDIDATES_PATH,
    ALL_SCREENED_STOCKS_PATH,
    POSITION_RECOMMENDATIONS_PATH,
    MODEL_PERFORMANCE_SUMMARY_PATH,
]


@dataclass(frozen=True)
class CheckResult:
    """Single validation result row."""

    check_id: str
    category: str
    check_name: str
    status: str
    severity: str
    message: str
    details: str
    created_at: str


def run_validation_harness() -> tuple[pd.DataFrame, dict[str, Any]]:
    """Run all harness checks and persist report artifacts."""
    ensure_research_files()
    created_at = datetime.now(timezone.utc).isoformat()
    results: list[CheckResult] = []

    _check_required_files(results, created_at)
    _check_required_columns(results, created_at)
    _check_real_price_file(results, created_at)
    _check_data_quality(results, created_at)
    _check_recommendation_logic(results, created_at)
    _check_pdf_report(results, created_at)
    _check_research_notes(results, created_at)

    report = pd.DataFrame([asdict(result) for result in results])
    summary = _build_summary(report, created_at)

    VALIDATION_DIR.mkdir(parents=True, exist_ok=True)
    report.to_csv(HARNESS_REPORT_PATH, index=False)
    HARNESS_SUMMARY_PATH.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return report, summary


def _check_required_files(results: list[CheckResult], created_at: str) -> None:
    for index, path in enumerate(REQUIRED_FILES, start=1):
        exists = path.exists()
        results.append(
            _result(
                check_id=f"FILE-{index:03d}",
                category="required_file",
                check_name=f"{_display_path(path)} 존재 여부",
                status="pass" if exists else "fail",
                severity="info" if exists else "critical",
                message=(
                    f"필수 파일이 존재합니다: {_display_path(path)}"
                    if exists
                    else f"필수 파일이 없습니다: {_display_path(path)}"
                ),
                details={"path": _display_path(path), "exists": exists},
                created_at=created_at,
            )
        )


def _check_required_columns(results: list[CheckResult], created_at: str) -> None:
    for index, (path, required_columns) in enumerate(CSV_COLUMN_REQUIREMENTS.items(), start=1):
        check_name = f"{_display_path(path)} 필수 컬럼"
        if not path.exists():
            results.append(
                _result(
                    check_id=f"COL-{index:03d}",
                    category="required_column",
                    check_name=check_name,
                    status="fail",
                    severity="critical",
                    message="컬럼 검사를 수행할 CSV 파일이 없습니다.",
                    details={"path": _display_path(path), "missing_file": True},
                    created_at=created_at,
                )
            )
            continue

        df, error = _read_csv(path)
        if error is not None or df is None:
            results.append(
                _result(
                    check_id=f"COL-{index:03d}",
                    category="required_column",
                    check_name=check_name,
                    status="fail",
                    severity="high",
                    message="CSV 파일을 읽을 수 없어 컬럼 검사를 실패했습니다.",
                    details={"path": _display_path(path), "error": error},
                    created_at=created_at,
                )
            )
            continue

        missing_columns = [column for column in required_columns if column not in df.columns]
        passed = not missing_columns
        results.append(
            _result(
                check_id=f"COL-{index:03d}",
                category="required_column",
                check_name=check_name,
                status="pass" if passed else "fail",
                severity="info" if passed else "high",
                message=(
                    "권장 컬럼이 모두 존재합니다."
                    if passed
                    else f"누락된 권장 컬럼이 있습니다: {', '.join(missing_columns)}"
                ),
                details={
                    "path": _display_path(path),
                    "required_columns": required_columns,
                    "missing_columns": missing_columns,
                },
                created_at=created_at,
            )
        )


def _check_real_price_file(results: list[CheckResult], created_at: str) -> None:
    """Validate optional user-provided real_prices.csv when it exists."""
    if not REAL_PRICES_PATH.exists():
        results.append(
            _result(
                check_id="REAL-001",
                category="real_price_data",
                check_name="data/raw/real_prices.csv 선택 입력 파일",
                status="pass",
                severity="info",
                message="real_prices.csv가 없어 샘플 가격 데이터를 사용합니다.",
                details={"path": _display_path(REAL_PRICES_PATH), "exists": False, "active_source": "sample_prices.csv"},
                created_at=created_at,
            )
        )
        return

    results.append(
        _result(
            check_id="REAL-001",
            category="real_price_data",
            check_name="data/raw/real_prices.csv 존재 여부",
            status="pass",
            severity="info",
            message="real_prices.csv가 존재하여 실제 사용자 입력 데이터로 인식합니다.",
            details={"path": _display_path(REAL_PRICES_PATH), "exists": True, "active_source": "real_prices.csv"},
            created_at=created_at,
        )
    )

    df, error = _read_csv(REAL_PRICES_PATH)
    if error is not None or df is None:
        results.append(
            _result(
                check_id="REAL-002",
                category="real_price_data",
                check_name="real_prices.csv 읽기 가능 여부",
                status="fail",
                severity="high",
                message="real_prices.csv를 읽을 수 없습니다.",
                details={"path": _display_path(REAL_PRICES_PATH), "error": error},
                created_at=created_at,
            )
        )
        return

    missing_columns = [column for column in PRICE_COLUMNS if column not in df.columns]
    results.append(
        _result(
            check_id="REAL-002",
            category="real_price_data",
            check_name="real_prices.csv 필수 컬럼",
            status="fail" if missing_columns else "pass",
            severity="high" if missing_columns else "info",
            message=(
                f"real_prices.csv 필수 컬럼이 누락되었습니다: {', '.join(missing_columns)}"
                if missing_columns
                else "real_prices.csv 필수 컬럼이 모두 존재합니다."
            ),
            details={
                "path": _display_path(REAL_PRICES_PATH),
                "required_columns": PRICE_COLUMNS,
                "missing_columns": missing_columns,
            },
            created_at=created_at,
        )
    )


def _check_data_quality(results: list[CheckResult], created_at: str) -> None:
    check_index = 1
    for path in DATA_QUALITY_CSVS:
        df, error = _read_csv(path) if path.exists() else (None, "file does not exist")
        if error is not None or df is None:
            results.append(
                _result(
                    check_id=f"DQ-{check_index:03d}",
                    category="data_quality",
                    check_name=f"{_display_path(path)} 읽기 가능 여부",
                    status="fail",
                    severity="high",
                    message="데이터 품질 검사를 수행할 CSV 파일을 읽을 수 없습니다.",
                    details={"path": _display_path(path), "error": error},
                    created_at=created_at,
                )
            )
            check_index += 1
            continue

        for result in _quality_results_for_csv(path, df, created_at, check_index):
            results.append(result)
            check_index += 1


def _quality_results_for_csv(
    path: Path,
    df: pd.DataFrame,
    created_at: str,
    start_index: int,
) -> list[CheckResult]:
    results: list[CheckResult] = []
    display_path = _display_path(path)

    def append_result(
        check_name: str,
        status: str,
        severity: str,
        message: str,
        details: dict[str, Any],
    ) -> None:
        results.append(
            _result(
                check_id=f"DQ-{start_index + len(results):03d}",
                category="data_quality",
                check_name=check_name,
                status=status,
                severity=severity,
                message=message,
                details=details,
                created_at=created_at,
            )
        )

    empty = df.empty
    append_result(
        check_name=f"{display_path} 비어 있음 검사",
        status="warning" if empty else "pass",
        severity="medium" if empty else "info",
        message="CSV 파일이 비어 있습니다." if empty else "CSV 파일에 데이터가 있습니다.",
        details={"path": display_path, "rows": int(len(df)), "columns": int(len(df.columns))},
    )

    if empty:
        return results

    nan_count = int(df.isna().sum().sum())
    cell_count = int(df.shape[0] * df.shape[1])
    nan_ratio = nan_count / cell_count if cell_count else 0.0
    nan_columns = {
        column: int(count)
        for column, count in df.isna().sum().items()
        if int(count) > 0
    }
    many_nan = nan_ratio > NAN_WARNING_RATIO
    append_result(
        check_name=f"{display_path} NaN 비율 검사",
        status="warning" if many_nan else "pass",
        severity="medium" if many_nan else "info",
        message=(
            f"NaN 값 비율이 높습니다: {nan_ratio:.2%}"
            if many_nan
            else f"NaN 값 비율이 허용 범위입니다: {nan_ratio:.2%}"
        ),
        details={
            "path": display_path,
            "nan_count": nan_count,
            "cell_count": cell_count,
            "nan_ratio": round(nan_ratio, 6),
            "warning_threshold": NAN_WARNING_RATIO,
            "nan_columns": nan_columns,
        },
    )

    inf_columns = _infinite_value_counts(df)
    has_inf = bool(inf_columns)
    append_result(
        check_name=f"{display_path} inf 값 검사",
        status="warning" if has_inf else "pass",
        severity="medium" if has_inf else "info",
        message=(
            "무한대 값이 포함된 컬럼이 있습니다."
            if has_inf
            else "무한대 값이 발견되지 않았습니다."
        ),
        details={"path": display_path, "inf_columns": inf_columns},
    )

    _append_price_quality_results(df, display_path, append_result)
    _append_volume_quality_results(df, display_path, append_result)
    _append_bid_ask_quality_results(df, display_path, append_result)
    _append_datetime_quality_results(df, display_path, append_result)
    _append_score_quality_results(path, df, display_path, append_result)
    _append_risk_reward_quality_results(df, display_path, append_result)

    return results


def _check_pdf_report(results: list[CheckResult], created_at: str) -> None:
    exists = DAILY_REPORT_PATH.exists()
    size = DAILY_REPORT_PATH.stat().st_size if exists else 0
    results.append(
        _result(
            check_id="PDF-001",
            category="pdf_report",
            check_name="daily_market_report.pdf 존재 여부",
            status="pass" if exists else "fail",
            severity="info" if exists else "critical",
            message=(
                "PDF 리포트 파일이 존재합니다."
                if exists
                else "PDF 리포트 파일이 없습니다."
            ),
            details={"path": _display_path(DAILY_REPORT_PATH), "exists": exists},
            created_at=created_at,
        )
    )
    results.append(
        _result(
            check_id="PDF-002",
            category="pdf_report",
            check_name="daily_market_report.pdf 파일 크기",
            status="pass" if size > 0 else "fail",
            severity="info" if size > 0 else "critical",
            message=(
                "PDF 리포트 파일 크기가 0보다 큽니다."
                if size > 0
                else "PDF 리포트 파일 크기가 0입니다."
            ),
            details={"path": _display_path(DAILY_REPORT_PATH), "size_bytes": size},
            created_at=created_at,
        )
    )


def _check_research_notes(results: list[CheckResult], created_at: str) -> None:
    """Validate research note files without treating empty notes as failures."""
    research_files = [
        (YOUTUBE_NOTES_PATH, "youtube_notes_template.csv 존재 여부"),
        (PROMPT_LIBRARY_PATH, "prompt_library.md 존재 여부"),
        (YOUTUBE_GUIDE_PATH, "youtube_sources_guide_ko.md 존재 여부"),
    ]
    for index, (path, check_name) in enumerate(research_files, start=1):
        exists = path.exists()
        results.append(
            _research_result(
                check_id=f"RES-{index:03d}",
                check_name=check_name,
                status="pass" if exists else "fail",
                severity="info" if exists else "high",
                message=(
                    f"연구 메모 관련 파일이 존재합니다: {_display_path(path)}"
                    if exists
                    else f"연구 메모 관련 파일이 없습니다: {_display_path(path)}"
                ),
                details={"path": _display_path(path), "exists": exists},
                created_at=created_at,
            )
        )

    df, error = _read_csv(YOUTUBE_NOTES_PATH) if YOUTUBE_NOTES_PATH.exists() else (None, "file does not exist")
    if error is not None or df is None:
        results.append(
            _research_result(
                check_id="RES-004",
                check_name="youtube_notes_template.csv 읽기 가능 여부",
                status="fail",
                severity="high",
                message="연구 메모 CSV를 읽을 수 없습니다.",
                details={"path": _display_path(YOUTUBE_NOTES_PATH), "error": error},
                created_at=created_at,
            )
        )
        return

    missing_columns = [column for column in RESEARCH_NOTE_COLUMNS if column not in df.columns]
    results.append(
        _research_result(
            check_id="RES-004",
            check_name="youtube_notes_template.csv 필수 컬럼",
            status="fail" if missing_columns else "pass",
            severity="high" if missing_columns else "info",
            message=(
                f"연구 메모 필수 컬럼이 누락되었습니다: {', '.join(missing_columns)}"
                if missing_columns
                else "연구 메모 필수 컬럼이 모두 존재합니다."
            ),
            details={"path": _display_path(YOUTUBE_NOTES_PATH), "missing_columns": missing_columns},
            created_at=created_at,
        )
    )

    if df.empty:
        results.append(
            _research_result(
                check_id="RES-005",
                check_name="연구 메모 비어 있음",
                status="pass",
                severity="info",
                message="연구 메모가 아직 비어 있습니다. 사용자가 직접 정리한 요약을 입력하면 됩니다.",
                details={"path": _display_path(YOUTUBE_NOTES_PATH), "rows": 0},
                created_at=created_at,
            )
        )
        return

    implementation_status = df.get("implementation_status", pd.Series(dtype=str)).fillna("").astype(str)
    validation_status = df.get("validation_status", pd.Series(dtype=str)).fillna("").astype(str)
    invalid_implementation = implementation_status.replace("", "idea").map(
        lambda value: value not in ALLOWED_IMPLEMENTATION_STATUSES
    )
    invalid_validation = validation_status.replace("", "not_tested").map(
        lambda value: value not in ALLOWED_VALIDATION_STATUSES
    )

    results.append(
        _research_result(
            check_id="RES-005",
            check_name="implementation_status 허용값 검사",
            status="fail" if int(invalid_implementation.sum()) > 0 else "pass",
            severity="medium" if int(invalid_implementation.sum()) > 0 else "info",
            message=(
                "허용되지 않은 implementation_status 값이 있습니다."
                if int(invalid_implementation.sum()) > 0
                else "implementation_status 값이 허용 목록 안에 있습니다."
            ),
            details={
                "invalid_count": int(invalid_implementation.sum()),
                "allowed_values": sorted(ALLOWED_IMPLEMENTATION_STATUSES),
            },
            created_at=created_at,
        )
    )
    results.append(
        _research_result(
            check_id="RES-006",
            check_name="validation_status 허용값 검사",
            status="fail" if int(invalid_validation.sum()) > 0 else "pass",
            severity="medium" if int(invalid_validation.sum()) > 0 else "info",
            message=(
                "허용되지 않은 validation_status 값이 있습니다."
                if int(invalid_validation.sum()) > 0
                else "validation_status 값이 허용 목록 안에 있습니다."
            ),
            details={
                "invalid_count": int(invalid_validation.sum()),
                "allowed_values": sorted(ALLOWED_VALIDATION_STATUSES),
            },
            created_at=created_at,
        )
    )

    video_url = df.get("video_url", pd.Series(dtype=str)).fillna("").astype(str).str.strip()
    source_type = df.get("source_type", pd.Series(dtype=str)).fillna("").astype(str).str.strip().str.lower()
    blank_youtube_url = (source_type == "youtube") & (video_url == "")
    results.append(
        _research_result(
            check_id="RES-007",
            check_name="video_url 비어 있음 검사",
            status="warning" if int(blank_youtube_url.sum()) > 0 else "pass",
            severity="low" if int(blank_youtube_url.sum()) > 0 else "info",
            message=(
                "youtube 소스 중 video_url이 비어 있는 행이 있습니다."
                if int(blank_youtube_url.sum()) > 0
                else "video_url 공백은 허용 범위입니다."
            ),
            details={"blank_youtube_url_count": int(blank_youtube_url.sum())},
            created_at=created_at,
        )
    )


def _check_recommendation_logic(results: list[CheckResult], created_at: str) -> None:
    check_index = 1

    scored, scored_error = _read_csv(SCORED_CANDIDATES_PATH) if SCORED_CANDIDATES_PATH.exists() else (None, "file does not exist")
    screened, screened_error = (
        _read_csv(ALL_SCREENED_STOCKS_PATH) if ALL_SCREENED_STOCKS_PATH.exists() else (None, "file does not exist")
    )
    positions, positions_error = (
        _read_csv(POSITION_RECOMMENDATIONS_PATH)
        if POSITION_RECOMMENDATIONS_PATH.exists()
        else (None, "file does not exist")
    )

    if scored is None:
        results.append(
            _recommendation_result(
                check_id=f"REC-{check_index:03d}",
                check_name="추천 로직 시나리오 입력 파일 검사",
                status="fail",
                severity="high",
                message="scored_candidates.csv를 읽을 수 없어 추천 로직 시나리오 검사를 수행할 수 없습니다.",
                details={"path": _display_path(SCORED_CANDIDATES_PATH), "error": scored_error},
                created_at=created_at,
            )
        )
        check_index += 1
    else:
        for result in [
            _scenario_strong_candidates(scored, created_at, check_index),
            _scenario_low_risk_reward(scored, created_at, check_index + 1),
            _scenario_trade_plan_prices(scored, created_at, check_index + 2),
        ]:
            results.append(result)
        check_index += 3

    spread_frames: list[tuple[Path, pd.DataFrame]] = []
    if scored is not None:
        spread_frames.append((SCORED_CANDIDATES_PATH, scored))
    if screened is not None:
        spread_frames.append((ALL_SCREENED_STOCKS_PATH, screened))
    if screened is None and screened_error is not None:
        results.append(
            _recommendation_result(
                check_id=f"REC-{check_index:03d}",
                check_name="스프레드 과도 종목 시나리오 입력 파일 검사",
                status="fail",
                severity="high",
                message="all_screened_stocks.csv를 읽을 수 없어 일부 스프레드 시나리오 검사를 수행할 수 없습니다.",
                details={"path": _display_path(ALL_SCREENED_STOCKS_PATH), "error": screened_error},
                created_at=created_at,
            )
        )
        check_index += 1

    if spread_frames:
        results.append(_scenario_excessive_spread(spread_frames, created_at, check_index))
        check_index += 1

    if positions is None:
        results.append(
            _recommendation_result(
                check_id=f"REC-{check_index:03d}",
                check_name="포지션 추천 시나리오 입력 파일 검사",
                status="fail",
                severity="high",
                message="position_recommendations.csv를 읽을 수 없어 추가 진입 시나리오 검사를 수행할 수 없습니다.",
                details={"path": _display_path(POSITION_RECOMMENDATIONS_PATH), "error": positions_error},
                created_at=created_at,
            )
        )
        return

    results.append(_scenario_no_add_to_losing_positions(positions, created_at, check_index))
    check_index += 1
    results.append(_scenario_profitable_add_possibility(positions, created_at, check_index))


def _scenario_strong_candidates(df: pd.DataFrame, created_at: str, check_index: int) -> CheckResult:
    required = {"score", "model_score", "grade", "entry_status", "risk_warning"}
    missing = sorted(required - set(df.columns))
    if missing:
        return _scenario_missing_columns("REC", check_index, "시나리오 1. 강한 후보 종목", missing, created_at)

    score = pd.to_numeric(df["score"], errors="coerce")
    model_score = pd.to_numeric(df["model_score"], errors="coerce")
    entry_status = _normalized_text(df["entry_status"])
    risk_warning = _normalized_text(df["risk_warning"])

    above_vwap = pd.Series(False, index=df.index)
    if {"close", "vwap"}.issubset(df.columns):
        close = pd.to_numeric(df["close"], errors="coerce")
        vwap = pd.to_numeric(df["vwap"], errors="coerce")
        above_vwap = close.notna() & vwap.notna() & (close > vwap)

    strong_condition = (score >= 70) & (
        above_vwap | entry_status.isin(ENTRY_ALLOWED_STATUSES)
    ) & ~risk_warning.map(_has_serious_risk_warning)
    expected = df["grade"].isin(["A", "B"]) & entry_status.isin(ENTRY_ALLOWED_STATUSES)
    violations = strong_condition & ~expected
    serious_risk = strong_condition & risk_warning.map(_has_serious_risk_warning)
    violation_count = int((violations | serious_risk).sum())
    candidate_count = int(strong_condition.sum())

    return _recommendation_result(
        check_id=f"REC-{check_index:03d}",
        check_name="시나리오 1. 강한 후보 종목",
        status="fail" if violation_count > 0 else "pass",
        severity="high" if violation_count > 0 else "info",
        message=(
            "강한 후보 조건 종목 중 기대 등급/진입상태/리스크 원칙 위반이 있습니다."
            if violation_count > 0
            else "강한 후보 조건 종목이 기대 원칙을 만족합니다."
        ),
        details={
            "path": _display_path(SCORED_CANDIDATES_PATH),
            "candidate_count": candidate_count,
            "violation_count": violation_count,
            "note": "model_score is strategy-specific and is not treated as a final candidate grade threshold",
            "sample_symbols": _symbols_for_mask(df, violations | serious_risk),
        },
        created_at=created_at,
    )


def _scenario_excessive_spread(
    frames: list[tuple[Path, pd.DataFrame]],
    created_at: str,
    check_index: int,
) -> CheckResult:
    total_candidates = 0
    missing_risk_count = 0
    entry_possible_count = 0
    unacceptable_status_count = 0
    samples: list[str] = []

    for path, df in frames:
        required = {"spread_pct", "entry_status", "risk_warning"}
        if not required.issubset(df.columns):
            continue

        spread = pd.to_numeric(df["spread_pct"], errors="coerce")
        excessive = spread.notna() & (spread > 0.5)
        if not excessive.any():
            continue

        entry_status = _normalized_text(df["entry_status"])
        risk_warning = _normalized_text(df["risk_warning"])
        has_risk_warning = risk_warning.map(_has_any_risk_warning)
        wait_or_avoid = entry_status.map(_is_wait_or_avoid_status)

        missing_risk = excessive & ~has_risk_warning
        entry_possible = excessive & (entry_status == "entry_possible")
        unacceptable_status = excessive & ~wait_or_avoid & (entry_status != "entry_possible")

        total_candidates += int(excessive.sum())
        missing_risk_count += int(missing_risk.sum())
        entry_possible_count += int(entry_possible.sum())
        unacceptable_status_count += int(unacceptable_status.sum())
        samples.extend(f"{_display_path(path)}:{symbol}" for symbol in _symbols_for_mask(df, missing_risk | entry_possible | unacceptable_status))

    if missing_risk_count > 0 or unacceptable_status_count > 0:
        status = "fail"
        severity = "high"
        message = "스프레드 과도 종목 중 risk_warning 또는 대기/회피 상태 원칙 위반이 있습니다."
    elif entry_possible_count > 0:
        status = "warning"
        severity = "medium"
        message = "스프레드 과도 종목이 entry_possible 상태입니다."
    else:
        status = "pass"
        severity = "info"
        message = "스프레드 과도 종목 시나리오가 기대 원칙을 만족합니다."

    return _recommendation_result(
        check_id=f"REC-{check_index:03d}",
        check_name="시나리오 2. 스프레드 과도 종목",
        status=status,
        severity=severity,
        message=message,
        details={
            "candidate_count": total_candidates,
            "missing_risk_warning_count": missing_risk_count,
            "entry_possible_count": entry_possible_count,
            "unacceptable_status_count": unacceptable_status_count,
            "sample_symbols": samples[:20],
        },
        created_at=created_at,
    )


def _scenario_low_risk_reward(df: pd.DataFrame, created_at: str, check_index: int) -> CheckResult:
    required = {"risk_reward_ratio", "entry_status"}
    missing = sorted(required - set(df.columns))
    if missing:
        return _scenario_missing_columns("REC", check_index, "시나리오 3. 손익비 부족 종목", missing, created_at)

    rr = pd.to_numeric(df["risk_reward_ratio"], errors="coerce")
    entry_status = _normalized_text(df["entry_status"])
    low_rr = rr.notna() & ~np.isinf(rr) & (rr < 1.5)
    entry_possible = low_rr & (entry_status == "entry_possible")
    invalid_status = low_rr & ~entry_status.isin({"avoid", "wait_for_pullback", "wait_for_breakout", "entry_possible"})

    if int(invalid_status.sum()) > 0:
        status = "fail"
        severity = "high"
        message = "손익비 부족 종목 중 허용되지 않은 entry_status가 있습니다."
    elif int(entry_possible.sum()) > 0:
        status = "warning"
        severity = "medium"
        message = "손익비 부족 종목이 entry_possible 상태입니다."
    else:
        status = "pass"
        severity = "info"
        message = "손익비 부족 종목 시나리오가 기대 원칙을 만족합니다."

    return _recommendation_result(
        check_id=f"REC-{check_index:03d}",
        check_name="시나리오 3. 손익비 부족 종목",
        status=status,
        severity=severity,
        message=message,
        details={
            "path": _display_path(SCORED_CANDIDATES_PATH),
            "candidate_count": int(low_rr.sum()),
            "entry_possible_count": int(entry_possible.sum()),
            "invalid_status_count": int(invalid_status.sum()),
            "sample_symbols": _symbols_for_mask(df, entry_possible | invalid_status),
        },
        created_at=created_at,
    )


def _scenario_trade_plan_prices(df: pd.DataFrame, created_at: str, check_index: int) -> CheckResult:
    required = {"entry_candidate_price", "recommended_stop_loss", "take_profit_1", "take_profit_2", "entry_status"}
    missing = sorted(required - set(df.columns))
    if missing:
        return _scenario_missing_columns("REC", check_index, "시나리오 4. 손절/익절 가격 관계", missing, created_at)

    entry = pd.to_numeric(df["entry_candidate_price"], errors="coerce")
    stop = pd.to_numeric(df["recommended_stop_loss"], errors="coerce")
    tp1 = pd.to_numeric(df["take_profit_1"], errors="coerce")
    tp2 = pd.to_numeric(df["take_profit_2"], errors="coerce")
    entry_status = _normalized_text(df["entry_status"])
    avoid = entry_status == "avoid"

    missing_values = entry.isna() | stop.isna() | tp1.isna() | tp2.isna()
    bad_relation = (stop >= entry) | (tp1 <= entry) | (tp2 < tp1)
    warnings = avoid & (missing_values | bad_relation)
    failures = ~avoid & (missing_values | bad_relation)

    if int(failures.sum()) > 0:
        status = "fail"
        severity = "high"
        message = "손절/익절 가격 관계가 기대 원칙을 위반한 종목이 있습니다."
    elif int(warnings.sum()) > 0:
        status = "warning"
        severity = "medium"
        message = "avoid 종목에 비어 있거나 불완전한 손절/익절 값이 있습니다."
    else:
        status = "pass"
        severity = "info"
        message = "손절/익절 가격 관계가 기대 원칙을 만족합니다."

    return _recommendation_result(
        check_id=f"REC-{check_index:03d}",
        check_name="시나리오 4. 손절/익절 가격 관계",
        status=status,
        severity=severity,
        message=message,
        details={
            "path": _display_path(SCORED_CANDIDATES_PATH),
            "failure_count": int(failures.sum()),
            "warning_count": int(warnings.sum()),
            "missing_value_count": int(missing_values.sum()),
            "bad_relation_count": int(bad_relation.sum()),
            "sample_symbols": _symbols_for_mask(df, failures | warnings),
        },
        created_at=created_at,
    )


def _scenario_no_add_to_losing_positions(df: pd.DataFrame, created_at: str, check_index: int) -> CheckResult:
    required = {"entry_price", "current_price", "add_position_status"}
    missing = sorted(required - set(df.columns))
    if missing:
        return _scenario_missing_columns("REC", check_index, "시나리오 5. 손실 중 추가 매수 금지", missing, created_at)

    entry = pd.to_numeric(df["entry_price"], errors="coerce")
    current = pd.to_numeric(df["current_price"], errors="coerce")
    add_status = _normalized_text(df["add_position_status"])
    losing = current.notna() & entry.notna() & (current < entry)
    violations = losing & (add_status != "no_add_position")

    return _recommendation_result(
        check_id=f"REC-{check_index:03d}",
        check_name="시나리오 5. 손실 중 추가 매수 금지",
        status="fail" if int(violations.sum()) > 0 else "pass",
        severity="high" if int(violations.sum()) > 0 else "info",
        message=(
            "손실 중인 포지션에 추가 매수 가능 상태가 있습니다."
            if int(violations.sum()) > 0
            else "손실 중인 포지션은 추가 매수 금지 원칙을 만족합니다."
        ),
        details={
            "path": _display_path(POSITION_RECOMMENDATIONS_PATH),
            "candidate_count": int(losing.sum()),
            "violation_count": int(violations.sum()),
            "sample_symbols": _symbols_for_mask(df, violations),
        },
        created_at=created_at,
    )


def _scenario_profitable_add_possibility(df: pd.DataFrame, created_at: str, check_index: int) -> CheckResult:
    required = {"entry_price", "current_price", "add_position_status"}
    missing = sorted(required - set(df.columns))
    if missing:
        return _scenario_missing_columns("REC", check_index, "시나리오 6. 수익 중 추가 진입 가능성", missing, created_at)

    entry = pd.to_numeric(df["entry_price"], errors="coerce")
    current = pd.to_numeric(df["current_price"], errors="coerce")
    add_status = _normalized_text(df["add_position_status"])
    profitable = current.notna() & entry.notna() & (current > entry)
    allowed = profitable & add_status.isin(ADD_ALLOWED_STATUSES)
    blocked = profitable & (add_status == "no_add_position")
    block_reason = _block_reason_series(df)
    blocked_with_reason = blocked & block_reason.map(lambda value: value != "")
    blocked_without_reason = blocked & ~blocked_with_reason
    unexpected = profitable & ~allowed & ~blocked

    if int(blocked_without_reason.sum() + unexpected.sum()) > 0:
        status = "fail"
        severity = "high"
        message = "수익 중인 포지션의 추가 진입 상태 또는 차단 사유가 기대 원칙을 위반했습니다."
    elif int(blocked_with_reason.sum()) > 0:
        status = "warning"
        severity = "medium"
        message = "수익 중인 포지션 중 차단 사유가 있어 no_add_position인 행이 있습니다."
    else:
        status = "pass"
        severity = "info"
        message = "수익 중인 포지션의 추가 진입 가능성 시나리오가 기대 원칙을 만족합니다."

    return _recommendation_result(
        check_id=f"REC-{check_index:03d}",
        check_name="시나리오 6. 수익 중 추가 진입 가능성",
        status=status,
        severity=severity,
        message=message,
        details={
            "path": _display_path(POSITION_RECOMMENDATIONS_PATH),
            "candidate_count": int(profitable.sum()),
            "allowed_count": int(allowed.sum()),
            "blocked_with_reason_count": int(blocked_with_reason.sum()),
            "blocked_without_reason_count": int(blocked_without_reason.sum()),
            "unexpected_status_count": int(unexpected.sum()),
            "sample_symbols": _symbols_for_mask(df, blocked_without_reason | unexpected | blocked_with_reason),
        },
        created_at=created_at,
    )


def _read_csv(path: Path) -> tuple[pd.DataFrame | None, str | None]:
    try:
        return pd.read_csv(path), None
    except Exception as exc:
        return None, str(exc)


def _append_price_quality_results(
    df: pd.DataFrame,
    display_path: str,
    append_result,
) -> None:
    present_columns = [column for column in PRICE_COLUMNS if column in df.columns]
    if not present_columns:
        return

    for column in present_columns:
        numeric = pd.to_numeric(df[column], errors="coerce")
        missing_or_non_numeric = int(numeric.isna().sum())
        inf_count = int(np.isinf(numeric).sum())
        invalid = numeric.notna() & ~np.isinf(numeric) & (numeric <= 0)
        invalid_count = int(invalid.sum())

        append_result(
            check_name=f"{display_path} {column} 가격 양수 검사",
            status="fail" if invalid_count > 0 else "pass",
            severity="high" if invalid_count > 0 else "info",
            message=(
                f"{column} 가격 컬럼에 0 이하 값이 있습니다."
                if invalid_count > 0
                else f"{column} 가격 컬럼은 모두 0보다 큽니다."
            ),
            details={
                "path": display_path,
                "column": column,
                "non_positive_count": invalid_count,
                "sample_symbols": _symbols_for_mask(df, invalid),
            },
        )

        has_missing_or_inf = missing_or_non_numeric > 0 or inf_count > 0
        append_result(
            check_name=f"{display_path} {column} 가격 NaN/inf 검사",
            status="warning" if has_missing_or_inf else "pass",
            severity="medium" if has_missing_or_inf else "info",
            message=(
                f"{column} 가격 컬럼에 NaN 또는 inf 값이 있습니다."
                if has_missing_or_inf
                else f"{column} 가격 컬럼에 NaN 또는 inf 값이 없습니다."
            ),
            details={
                "path": display_path,
                "column": column,
                "nan_or_non_numeric_count": missing_or_non_numeric,
                "inf_count": inf_count,
            },
        )

    if {"high", "low"}.issubset(df.columns):
        high = pd.to_numeric(df["high"], errors="coerce")
        low = pd.to_numeric(df["low"], errors="coerce")
        invalid_high_low = high.notna() & low.notna() & (high < low)
        invalid_count = int(invalid_high_low.sum())
        append_result(
            check_name=f"{display_path} high/low 관계 검사",
            status="fail" if invalid_count > 0 else "pass",
            severity="high" if invalid_count > 0 else "info",
            message=(
                "high가 low보다 작은 행이 있습니다."
                if invalid_count > 0
                else "high/low 관계가 정상입니다."
            ),
            details={
                "path": display_path,
                "invalid_count": invalid_count,
                "sample_symbols": _symbols_for_mask(df, invalid_high_low),
            },
        )

    if {"close", "high", "low"}.issubset(df.columns):
        close = pd.to_numeric(df["close"], errors="coerce")
        high = pd.to_numeric(df["high"], errors="coerce")
        low = pd.to_numeric(df["low"], errors="coerce")
        outside_range = close.notna() & high.notna() & low.notna() & ((close > high) | (close < low))
        outside_count = int(outside_range.sum())
        append_result(
            check_name=f"{display_path} close 가격 범위 검사",
            status="warning" if outside_count > 0 else "pass",
            severity="medium" if outside_count > 0 else "info",
            message=(
                "close가 high보다 크거나 low보다 작은 행이 있습니다."
                if outside_count > 0
                else "close가 high/low 범위 안에 있습니다."
            ),
            details={
                "path": display_path,
                "outside_range_count": outside_count,
                "sample_symbols": _symbols_for_mask(df, outside_range),
            },
        )


def _append_volume_quality_results(
    df: pd.DataFrame,
    display_path: str,
    append_result,
) -> None:
    present_columns = [column for column in VOLUME_COLUMNS if column in df.columns]
    if not present_columns:
        return

    numeric_columns: dict[str, pd.Series] = {}
    for column in present_columns:
        numeric = pd.to_numeric(df[column], errors="coerce")
        numeric_columns[column] = numeric

        negative = numeric.notna() & (numeric < 0)
        negative_count = int(negative.sum())
        append_result(
            check_name=f"{display_path} {column} 음수 검사",
            status="fail" if negative_count > 0 else "pass",
            severity="high" if negative_count > 0 else "info",
            message=(
                f"{column} 거래량 컬럼에 음수 값이 있습니다."
                if negative_count > 0
                else f"{column} 거래량 컬럼에 음수 값이 없습니다."
            ),
            details={
                "path": display_path,
                "column": column,
                "negative_count": negative_count,
                "sample_symbols": _symbols_for_mask(df, negative),
            },
        )

        nan_count = int(numeric.isna().sum())
        append_result(
            check_name=f"{display_path} {column} NaN 검사",
            status="warning" if nan_count > 0 else "pass",
            severity="medium" if nan_count > 0 else "info",
            message=(
                f"{column} 거래량 컬럼에 NaN 값이 있습니다."
                if nan_count > 0
                else f"{column} 거래량 컬럼에 NaN 값이 없습니다."
            ),
            details={"path": display_path, "column": column, "nan_count": nan_count},
        )

    total_volume = sum(series.fillna(0) for series in numeric_columns.values())
    zero_total = total_volume == 0
    zero_total_count = int(zero_total.sum())
    append_result(
        check_name=f"{display_path} 전체 거래량 0 검사",
        status="warning" if zero_total_count > 0 else "pass",
        severity="medium" if zero_total_count > 0 else "info",
        message=(
            "전체 거래량이 0인 행이 있습니다."
            if zero_total_count > 0
            else "전체 거래량이 0인 행이 없습니다."
        ),
        details={
            "path": display_path,
            "volume_columns": present_columns,
            "zero_total_volume_count": zero_total_count,
            "sample_symbols": _symbols_for_mask(df, zero_total),
        },
    )


def _append_bid_ask_quality_results(
    df: pd.DataFrame,
    display_path: str,
    append_result,
) -> None:
    if {"bid", "ask"}.issubset(df.columns):
        bid = pd.to_numeric(df["bid"], errors="coerce")
        ask = pd.to_numeric(df["ask"], errors="coerce")

        ask_less_bid = ask.notna() & bid.notna() & (ask < bid)
        ask_less_count = int(ask_less_bid.sum())
        append_result(
            check_name=f"{display_path} ask/bid 역전 검사",
            status="fail" if ask_less_count > 0 else "pass",
            severity="high" if ask_less_count > 0 else "info",
            message=(
                "ask가 bid보다 작은 행이 있습니다."
                if ask_less_count > 0
                else "ask가 bid보다 작은 행이 없습니다."
            ),
            details={
                "path": display_path,
                "ask_less_than_bid_count": ask_less_count,
                "sample_symbols": _symbols_for_mask(df, ask_less_bid),
            },
        )

        ask_equal_bid = ask.notna() & bid.notna() & (ask == bid)
        ask_equal_count = int(ask_equal_bid.sum())
        append_result(
            check_name=f"{display_path} ask/bid 동일값 검사",
            status="warning" if ask_equal_count > 0 else "pass",
            severity="low" if ask_equal_count > 0 else "info",
            message=(
                "ask와 bid가 같은 행이 있습니다."
                if ask_equal_count > 0
                else "ask와 bid가 같은 행이 없습니다."
            ),
            details={
                "path": display_path,
                "ask_equal_bid_count": ask_equal_count,
                "sample_symbols": _symbols_for_mask(df, ask_equal_bid),
            },
        )

    if "spread_pct" in df.columns:
        spread = pd.to_numeric(df["spread_pct"], errors="coerce")
        spread_above_half = spread.notna() & (spread > 0.5)
        spread_above_five = spread.notna() & (spread > 5)
        handled_spread = _handled_excessive_spread_mask(df) if "all_screened_stocks.csv" in display_path else pd.Series(False, index=df.index)
        unhandled_spread_above_half = spread_above_half & ~handled_spread
        half_count = int(spread_above_half.sum())
        unhandled_half_count = int(unhandled_spread_above_half.sum())
        handled_half_count = int((spread_above_half & handled_spread).sum())
        five_count = int(spread_above_five.sum())

        append_result(
            check_name=f"{display_path} spread_pct 0.5 초과 검사",
            status="warning" if unhandled_half_count > 0 else "pass",
            severity="medium" if unhandled_half_count > 0 else "info",
            message=(
                "spread_pct가 0.5를 초과했지만 리스크 제외 처리가 되지 않은 행이 있습니다."
                if unhandled_half_count > 0
                else "spread_pct 0.5 초과 행이 없거나 리스크 제외 처리되었습니다."
            ),
            details={
                "path": display_path,
                "spread_above_0_5_count": half_count,
                "handled_spread_above_0_5_count": handled_half_count,
                "unhandled_spread_above_0_5_count": unhandled_half_count,
                "sample_symbols": _symbols_for_mask(df, unhandled_spread_above_half),
            },
        )
        append_result(
            check_name=f"{display_path} spread_pct 5 초과 검사",
            status="warning" if five_count > 0 else "pass",
            severity="high" if five_count > 0 else "info",
            message=(
                "spread_pct가 5를 초과한 고위험 행이 있습니다."
                if five_count > 0
                else "spread_pct가 5를 초과한 행이 없습니다."
            ),
            details={
                "path": display_path,
                "spread_above_5_count": five_count,
                "sample_symbols": _symbols_for_mask(df, spread_above_five),
            },
        )


def _append_datetime_quality_results(
    df: pd.DataFrame,
    display_path: str,
    append_result,
) -> None:
    if "datetime" not in df.columns:
        return

    parsed = pd.to_datetime(df["datetime"], errors="coerce")
    failed = df["datetime"].notna() & parsed.isna()
    failed_count = int(failed.sum())
    append_result(
        check_name=f"{display_path} datetime 파싱 검사",
        status="warning" if failed_count > 0 else "pass",
        severity="medium" if failed_count > 0 else "info",
        message=(
            "datetime 컬럼에 파싱 실패 값이 있습니다."
            if failed_count > 0
            else "datetime 컬럼이 정상적으로 파싱됩니다."
        ),
        details={
            "path": display_path,
            "parse_failed_count": failed_count,
            "sample_symbols": _symbols_for_mask(df, failed),
        },
    )

    if "symbol" not in df.columns:
        return

    duplicate_mask = parsed.notna() & df.assign(_parsed_datetime=parsed).duplicated(
        subset=["symbol", "_parsed_datetime"],
        keep=False,
    )
    duplicate_count = int(duplicate_mask.sum())
    append_result(
        check_name=f"{display_path} symbol/datetime 중복 검사",
        status="warning" if duplicate_count > 0 else "pass",
        severity="medium" if duplicate_count > 0 else "info",
        message=(
            "symbol + datetime 중복 행이 있습니다."
            if duplicate_count > 0
            else "symbol + datetime 중복 행이 없습니다."
        ),
        details={
            "path": display_path,
            "duplicate_symbol_datetime_count": duplicate_count,
            "sample_symbols": _symbols_for_mask(df, duplicate_mask),
        },
        )


def _handled_excessive_spread_mask(df: pd.DataFrame) -> pd.Series:
    """Return rows where high spread is explicitly handled as risk exclusion."""
    handled = pd.Series(False, index=df.index)
    if "entry_status" in df.columns:
        status = _normalized_text(df["entry_status"])
        handled = handled | status.map(_is_wait_or_avoid_status)
    if "risk_warning" in df.columns:
        risk_warning = _normalized_text(df["risk_warning"])
        handled = handled | risk_warning.str.contains("spread", na=False)
    if "exclude_reason" in df.columns:
        exclude_reason = _normalized_text(df["exclude_reason"])
        handled = handled | exclude_reason.str.contains("spread_above_0_5pct", na=False)
    if "passed_filter" in df.columns:
        passed_filter = df["passed_filter"].astype(str).str.strip().str.lower().isin(["true", "1", "yes"])
        handled = handled & ~passed_filter
    return handled


def _append_score_quality_results(
    path: Path,
    df: pd.DataFrame,
    display_path: str,
    append_result,
) -> None:
    target_columns: list[str] = []
    if path == SCORED_CANDIDATES_PATH:
        target_columns = ["score", "model_score"]
    elif path == ALL_SCREENED_STOCKS_PATH:
        target_columns = ["score"]

    for column in target_columns:
        if column not in df.columns:
            continue

        numeric = pd.to_numeric(df[column], errors="coerce")
        nan_count = int(numeric.isna().sum())
        append_result(
            check_name=f"{display_path} {column} NaN 검사",
            status="warning" if nan_count > 0 else "pass",
            severity="medium" if nan_count > 0 else "info",
            message=(
                f"{column} 점수 컬럼에 NaN 값이 있습니다."
                if nan_count > 0
                else f"{column} 점수 컬럼에 NaN 값이 없습니다."
            ),
            details={"path": display_path, "column": column, "nan_count": nan_count},
        )

        out_of_range = numeric.notna() & ((numeric < 0) | (numeric > 100))
        out_of_range_count = int(out_of_range.sum())
        append_result(
            check_name=f"{display_path} {column} 범위 검사",
            status="warning" if out_of_range_count > 0 else "pass",
            severity="medium" if out_of_range_count > 0 else "info",
            message=(
                f"{column} 값이 0~100 범위를 벗어난 행이 있습니다."
                if out_of_range_count > 0
                else f"{column} 값이 0~100 범위 안에 있습니다."
            ),
            details={
                "path": display_path,
                "column": column,
                "out_of_range_count": out_of_range_count,
                "sample_symbols": _symbols_for_mask(df, out_of_range),
            },
        )

        all_zero = bool(numeric.notna().any() and (numeric.fillna(0) == 0).all())
        append_result(
            check_name=f"{display_path} {column} 전체 0 검사",
            status="warning" if all_zero else "pass",
            severity="medium" if all_zero else "info",
            message=(
                f"{column} 점수가 모두 0입니다."
                if all_zero
                else f"{column} 점수가 모두 0인 상태가 아닙니다."
            ),
            details={"path": display_path, "column": column, "all_zero": all_zero},
        )


def _append_risk_reward_quality_results(
    df: pd.DataFrame,
    display_path: str,
    append_result,
) -> None:
    if "risk_reward_ratio" not in df.columns:
        return

    rr = pd.to_numeric(df["risk_reward_ratio"], errors="coerce")
    nan_or_inf = rr.isna() | np.isinf(rr)
    nan_or_inf_count = int(nan_or_inf.sum())
    append_result(
        check_name=f"{display_path} risk_reward_ratio NaN/inf 검사",
        status="warning" if nan_or_inf_count > 0 else "pass",
        severity="medium" if nan_or_inf_count > 0 else "info",
        message=(
            "risk_reward_ratio에 NaN 또는 inf 값이 있습니다."
            if nan_or_inf_count > 0
            else "risk_reward_ratio에 NaN 또는 inf 값이 없습니다."
        ),
        details={
            "path": display_path,
            "nan_or_inf_count": nan_or_inf_count,
            "sample_symbols": _symbols_for_mask(df, nan_or_inf),
        },
    )

    negative = rr.notna() & ~np.isinf(rr) & (rr < 0)
    negative_count = int(negative.sum())
    append_result(
        check_name=f"{display_path} risk_reward_ratio 음수 검사",
        status="warning" if negative_count > 0 else "pass",
        severity="medium" if negative_count > 0 else "info",
        message=(
            "risk_reward_ratio가 0 미만인 행이 있습니다."
            if negative_count > 0
            else "risk_reward_ratio가 0 미만인 행이 없습니다."
        ),
        details={
            "path": display_path,
            "negative_count": negative_count,
            "sample_symbols": _symbols_for_mask(df, negative),
        },
    )

    if "entry_status" not in df.columns:
        return

    low_rr_entry = rr.notna() & ~np.isinf(rr) & (rr < 1.5) & (df["entry_status"] == "entry_possible")
    low_rr_entry_count = int(low_rr_entry.sum())
    append_result(
        check_name=f"{display_path} entry_possible 손익비 검사",
        status="warning" if low_rr_entry_count > 0 else "pass",
        severity="medium" if low_rr_entry_count > 0 else "info",
        message=(
            "entry_possible인데 risk_reward_ratio가 1.5 미만인 행이 있습니다."
            if low_rr_entry_count > 0
            else "entry_possible 행의 risk_reward_ratio가 1.5 이상입니다."
        ),
        details={
            "path": display_path,
            "low_rr_entry_possible_count": low_rr_entry_count,
            "sample_symbols": _symbols_for_mask(df, low_rr_entry),
        },
    )


def _recommendation_result(
    check_id: str,
    check_name: str,
    status: str,
    severity: str,
    message: str,
    details: dict[str, Any],
    created_at: str,
) -> CheckResult:
    return _result(
        check_id=check_id,
        category="recommendation_logic",
        check_name=check_name,
        status=status,
        severity=severity,
        message=message,
        details=details,
        created_at=created_at,
    )


def _research_result(
    check_id: str,
    check_name: str,
    status: str,
    severity: str,
    message: str,
    details: dict[str, Any],
    created_at: str,
) -> CheckResult:
    """Build a research note validation result row."""
    return _result(
        check_id=check_id,
        category="research_notes",
        check_name=check_name,
        status=status,
        severity=severity,
        message=message,
        details=details,
        created_at=created_at,
    )


def _scenario_missing_columns(
    prefix: str,
    check_index: int,
    check_name: str,
    missing_columns: list[str],
    created_at: str,
) -> CheckResult:
    return _recommendation_result(
        check_id=f"{prefix}-{check_index:03d}",
        check_name=check_name,
        status="fail",
        severity="high",
        message="추천 로직 시나리오 검사에 필요한 컬럼이 없습니다.",
        details={"missing_columns": missing_columns},
        created_at=created_at,
    )


def _normalized_text(series: pd.Series) -> pd.Series:
    return series.fillna("").astype(str).str.strip().str.lower()


def _has_any_risk_warning(value: str) -> bool:
    normalized = str(value).strip().lower()
    return normalized not in {"", "none", "nan", "no", "false"}


def _has_serious_risk_warning(value: str) -> bool:
    normalized = str(value).strip().lower()
    if normalized in {"", "none", "nan", "low", "no", "false"}:
        return False
    return any(keyword in normalized for keyword in SERIOUS_RISK_KEYWORDS)


def _is_wait_or_avoid_status(value: str) -> bool:
    normalized = str(value).strip().lower()
    return normalized in WAIT_OR_AVOID_STATUSES or normalized.startswith("wait")


def _block_reason_series(df: pd.DataFrame) -> pd.Series:
    reason_columns = [
        "add_position_reason",
        "exit_warning",
        "position_status_recommendation",
        "risk_after_add_position",
    ]
    available = [column for column in reason_columns if column in df.columns]
    if not available:
        return pd.Series("", index=df.index)

    reason = pd.Series("", index=df.index, dtype="object")
    for column in available:
        values = df[column].fillna("").astype(str).str.strip()
        reason = reason.where(reason != "", values)
    return reason


def _infinite_value_counts(df: pd.DataFrame) -> dict[str, int]:
    counts: dict[str, int] = {}
    for column in df.columns:
        numeric = pd.to_numeric(df[column], errors="coerce")
        count = int(np.isinf(numeric).sum())
        if count > 0:
            counts[str(column)] = count
    return counts


def _symbols_for_mask(df: pd.DataFrame, mask: pd.Series) -> list[str]:
    if "symbol" not in df.columns:
        return []
    return df.loc[mask, "symbol"].astype(str).head(20).tolist()


def _build_summary(report: pd.DataFrame, created_at: str) -> dict[str, Any]:
    counts = report["status"].value_counts().to_dict()
    severity_counts = report["severity"].value_counts().to_dict()
    data_quality = report[report["category"] == "data_quality"]
    data_quality_counts = data_quality["status"].value_counts().to_dict()
    recommendation_logic = report[report["category"] == "recommendation_logic"]
    recommendation_counts = recommendation_logic["status"].value_counts().to_dict()
    return {
        "created_at": created_at,
        "total_checks": int(len(report)),
        "pass": int(counts.get("pass", 0)),
        "warning": int(counts.get("warning", 0)),
        "fail": int(counts.get("fail", 0)),
        "data_quality_warnings": int(data_quality_counts.get("warning", 0)),
        "data_quality_failures": int(data_quality_counts.get("fail", 0)),
        "recommendation_logic_pass": int(recommendation_counts.get("pass", 0)),
        "recommendation_logic_warnings": int(recommendation_counts.get("warning", 0)),
        "recommendation_logic_failures": int(recommendation_counts.get("fail", 0)),
        "severity_counts": {str(key): int(value) for key, value in severity_counts.items()},
        "report_path": _display_path(HARNESS_REPORT_PATH),
        "summary_path": _display_path(HARNESS_SUMMARY_PATH),
    }


def _result(
    check_id: str,
    category: str,
    check_name: str,
    status: str,
    severity: str,
    message: str,
    details: dict[str, Any],
    created_at: str,
) -> CheckResult:
    return CheckResult(
        check_id=check_id,
        category=category,
        check_name=check_name,
        status=status,
        severity=severity,
        message=message,
        details=json.dumps(details, ensure_ascii=False, sort_keys=True),
        created_at=created_at,
    )


def _display_path(path: Path) -> str:
    try:
        return path.relative_to(Path.cwd()).as_posix()
    except ValueError:
        return path.as_posix()


def _print_console_summary(summary: dict[str, Any]) -> None:
    print("\n해외주식 의사결정 지원 시스템 검증 하네스 실행")
    print(f"전체 검증 항목 수: {summary['total_checks']}")
    print(f"통과: {summary['pass']}")
    print(f"경고: {summary['warning']}")
    print(f"실패: {summary['fail']}")
    print(f"데이터 품질 경고 수: {summary['data_quality_warnings']}")
    print(
        "추천 로직 검증: "
        f"통과 {summary['recommendation_logic_pass']}, "
        f"경고 {summary['recommendation_logic_warnings']}, "
        f"실패 {summary['recommendation_logic_failures']}"
    )
    print(f"검증 결과 파일: {summary['report_path']}")
    print(f"검증 요약 파일: {summary['summary_path']}")


def main() -> None:
    """CLI entry point for `python -m src.validation_harness`."""
    _, summary = run_validation_harness()
    _print_console_summary(summary)


if __name__ == "__main__":
    main()
