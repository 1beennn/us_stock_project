"""Daily Korean PDF report generation."""

from __future__ import annotations

import textwrap
import json
from datetime import datetime
from os import environ
from pathlib import Path
from typing import Any

import pandas as pd

from .config import (
    ALL_SCREENED_STOCKS_PATH,
    DAILY_REPORT_PATH,
    OUTPUT_REPORT_DIR,
    PROCESSED_DATA_DIR,
)
from .display import enrich_candidate_display, enrich_position_display
from .research_note_manager import RESEARCH_NOTICE, get_research_summary, load_research_notes


INVESTMENT_NOTICE = (
    "본 리포트는 투자 권유나 수익 보장을 목적으로 하지 않습니다. "
    "모든 투자 판단과 책임은 사용자 본인에게 있으며, 본 시스템은 데이터 기반 참고 정보를 "
    "제공하는 의사결정 보조 도구입니다. 실제 매수·매도 주문은 사용자가 직접 판단해야 하며, "
    "자동매매 기능은 포함되어 있지 않습니다. 검증 하네스는 시스템 안정성 검증 도구이며, "
    "투자 성과를 보장하지 않습니다."
)

VALIDATION_DIR = PROCESSED_DATA_DIR / "validation"
HARNESS_REPORT_PATH = VALIDATION_DIR / "harness_report.csv"
HARNESS_SUMMARY_PATH = VALIDATION_DIR / "harness_summary.json"


def find_korean_font_candidates() -> list[Path]:
    """Return Korean-capable font candidates for Windows, macOS, and Linux."""
    windows_font_dirs = [
        Path(value) / "Fonts"
        for value in (environ.get("WINDIR"), environ.get("SystemRoot"))
        if value
    ]
    windows_fonts = [
        font_dir / font_name
        for font_dir in windows_font_dirs
        for font_name in ("malgun.ttf", "malgunbd.ttf", "gulim.ttc", "batang.ttc")
    ]
    return [
        Path("/System/Library/Fonts/AppleSDGothicNeo.ttc"),
        Path("/Library/Fonts/AppleGothic.ttf"),
        Path("/System/Library/Fonts/Supplemental/AppleGothic.ttf"),
        Path("/usr/share/fonts/truetype/nanum/NanumGothic.ttf"),
        Path("/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf"),
        Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
        Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"),
        *windows_fonts,
    ]


def register_korean_font() -> str:
    """Register a Korean font for ReportLab when one is available."""
    try:
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont

        for font_path in find_korean_font_candidates():
            if not font_path.exists():
                continue
            try:
                pdfmetrics.registerFont(TTFont("KoreanFont", str(font_path)))
                return "KoreanFont"
            except Exception:
                continue
    except Exception:
        pass
    return "Helvetica"


def generate_daily_market_report(
    candidates: pd.DataFrame,
    position_recommendations: pd.DataFrame,
    classified_news: pd.DataFrame,
    output_path: Path = DAILY_REPORT_PATH,
    model_performance: pd.DataFrame | None = None,
) -> Path:
    """Generate the daily Korean market report PDF."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_REPORT_DIR.mkdir(parents=True, exist_ok=True)

    try:
        _generate_reportlab_pdf(
            candidates,
            position_recommendations,
            classified_news,
            output_path,
            model_performance,
        )
    except Exception:
        # reportlab 또는 폰트 등록 문제로 실패해도 전체 파이프라인은 중단하지 않는다.
        _generate_fallback_pdf(candidates, position_recommendations, classified_news, output_path, model_performance)

    mirror_path = OUTPUT_REPORT_DIR / output_path.name
    if mirror_path != output_path:
        try:
            mirror_path.write_bytes(output_path.read_bytes())
        except Exception:
            pass
    return output_path


def _generate_reportlab_pdf(
    candidates: pd.DataFrame,
    position_recommendations: pd.DataFrame,
    classified_news: pd.DataFrame,
    output_path: Path,
    model_performance: pd.DataFrame | None = None,
) -> None:
    """Generate a Korean PDF with ReportLab."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    font_name = register_korean_font()
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="KoTitle", fontName=font_name, fontSize=21, leading=27))
    styles.add(ParagraphStyle(name="KoSubtitle", fontName=font_name, fontSize=12, leading=17))
    styles.add(ParagraphStyle(name="KoHeading", fontName=font_name, fontSize=14, leading=18, spaceBefore=8))
    styles.add(ParagraphStyle(name="KoBody", fontName=font_name, fontSize=9, leading=13))
    styles.add(ParagraphStyle(name="KoSmall", fontName=font_name, fontSize=7, leading=9))

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=landscape(A4),
        rightMargin=10 * mm,
        leftMargin=10 * mm,
        topMargin=9 * mm,
        bottomMargin=9 * mm,
    )

    candidates_ko = enrich_candidate_display(candidates)
    positions_ko = enrich_position_display(position_recommendations)
    all_screened = enrich_candidate_display(_safe_read_csv(ALL_SCREENED_STOCKS_PATH))
    harness_report = _safe_read_csv(HARNESS_REPORT_PATH)
    harness_summary = _safe_read_json(HARNESS_SUMMARY_PATH)
    research_summary = get_research_summary(load_research_notes())
    research_summary = get_research_summary(load_research_notes())
    story = []
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")

    story.append(Paragraph("해외주식 단기매매 의사결정 지원 리포트", styles["KoTitle"]))
    story.append(Spacer(1, 6))
    story.append(
        Paragraph("시장 데이터 기반 후보 종목·전략 모델·진입가·손절가·익절가·리스크 요약", styles["KoSubtitle"])
    )
    story.append(Spacer(1, 8))
    story.append(Paragraph(f"생성일: {generated_at}", styles["KoBody"]))
    story.append(Paragraph(f"투자 유의사항: {INVESTMENT_NOTICE}", styles["KoBody"]))
    story.append(Spacer(1, 12))

    story.append(Paragraph("1. 오늘의 핵심 요약", styles["KoHeading"]))
    for line in _key_summary_lines(candidates_ko, all_screened, positions_ko, harness_summary):
        story.append(Paragraph(line, styles["KoBody"]))

    story.append(Paragraph("2. 전체 universe 분석 요약", styles["KoHeading"]))
    for line in _universe_summary_lines(candidates_ko, all_screened):
        story.append(Paragraph(line, styles["KoBody"]))

    story.append(Paragraph("3. 단기매매 후보 TOP 10", styles["KoHeading"]))
    story.append(_candidate_table(candidates_ko, styles["KoSmall"]))
    story.append(PageBreak())

    story.append(Paragraph("4. 전략 모델 성과 요약", styles["KoHeading"]))
    story.append(_model_performance_table(model_performance, styles["KoSmall"]))

    story.append(Paragraph("5. 진입·손절·익절 추천 요약", styles["KoHeading"]))
    story.append(_entry_exit_table(candidates_ko, styles["KoSmall"]))

    story.append(Paragraph("6. 추가 진입 및 비중 조절 추천", styles["KoHeading"]))
    story.append(_position_table(positions_ko, styles["KoSmall"]))

    story.append(Paragraph("7. 리스크 경고 종목", styles["KoHeading"]))
    story.append(_risk_warning_table(candidates_ko, all_screened, styles["KoSmall"]))

    story.append(Paragraph("8. 주요 뉴스 요약", styles["KoHeading"]))
    for line in _news_summary_lines(classified_news):
        story.append(Paragraph(line, styles["KoSmall"]))

    story.append(Paragraph("9. 검증 하네스 결과", styles["KoHeading"]))
    for line in _harness_summary_lines(harness_report, harness_summary):
        story.append(Paragraph(line, styles["KoBody"]))
    story.append(_harness_warning_table(harness_report, styles["KoSmall"]))

    story.append(Paragraph("10. 전략 연구 메모 요약", styles["KoHeading"]))
    for line in _research_summary_lines(research_summary):
        story.append(Paragraph(line, styles["KoBody"]))

    story.append(Paragraph("11. 투자 유의사항", styles["KoHeading"]))
    story.append(Paragraph(INVESTMENT_NOTICE, styles["KoBody"]))

    for item in story:
        if isinstance(item, Table):
            item.setStyle(_table_style(font_name, colors))
    doc.build(story)


def _table_style(font_name: str, colors) -> object:
    """Return a consistent table style."""
    from reportlab.platypus import TableStyle

    return TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#d1d5db")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("FONTNAME", (0, 0), (-1, -1), font_name),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ]
    )


def _candidate_table(candidates: pd.DataFrame, style) -> object:
    """Build TOP 10 candidate table."""
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, Table

    headers = ["티커", "섹터", "점수", "등급", "최고 전략 모델", "진입 후보가", "추천 손절가", "1차 익절가", "2차 익절가", "손익비", "리스크 경고"]
    fields = [
        "symbol",
        "sector",
        "score",
        "grade",
        "best_model",
        "entry_candidate_price",
        "recommended_stop_loss",
        "take_profit_1",
        "take_profit_2",
        "risk_reward_ratio",
        "risk_warning_ko",
    ]
    data = [headers]
    top = _sort_by_score(candidates).head(10) if not candidates.empty else pd.DataFrame(columns=fields)
    for _, row in top.iterrows():
        data.append([Paragraph(_fmt(row.get(field, "")), style) for field in fields])
    if len(data) == 1:
        data.append(["후보 없음", "", "", "", "", "", "", "", "", "", ""])
    return Table(
        data,
        repeatRows=1,
        colWidths=[17 * mm, 24 * mm, 16 * mm, 13 * mm, 38 * mm, 24 * mm, 24 * mm, 23 * mm, 23 * mm, 18 * mm, 45 * mm],
    )


def _entry_exit_table(candidates: pd.DataFrame, style) -> object:
    """Build entry, stop, take-profit, and R/R table."""
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, Table

    headers = ["티커", "진입 상태", "손절 근거", "익절 계획", "손익비", "진입 보류/리스크"]
    fields = [
        "symbol",
        "entry_status_ko",
        "stop_loss_reason",
        "take_profit_reason",
        "risk_reward_ratio",
        "risk_warning_ko",
    ]
    data = [headers]
    top = _sort_by_score(candidates).head(10) if not candidates.empty else pd.DataFrame(columns=fields)
    for _, row in top.iterrows():
        row_values = [Paragraph(_fmt(row.get(field, "")), style) for field in fields]
        if pd.to_numeric(row.get("risk_reward_ratio", 0), errors="coerce") < 1.5:
            row_values[-1] = Paragraph("손익비 부족으로 진입 보류 검토", style)
        data.append(row_values)
    if len(data) == 1:
        data.append(["후보 없음", "", "", "", "", ""])
    return Table(data, repeatRows=1, colWidths=[24 * mm, 34 * mm, 72 * mm, 72 * mm, 24 * mm, 58 * mm])


def _position_table(positions: pd.DataFrame, style) -> object:
    """Build add-position and exposure table."""
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, Table

    headers = ["티커", "현재가", "평균단가", "추가 진입 상태", "추천 추가 비중", "추가 후 리스크"]
    fields = [
        "symbol",
        "current_price",
        "entry_price",
        "add_position_status_ko",
        "recommended_add_size_pct",
        "risk_after_add_position",
    ]
    data = [headers]
    if not positions.empty:
        for _, row in positions.iterrows():
            data.append([Paragraph(_fmt(row.get(field, "")), style) for field in fields])
    if len(data) == 1:
        data.append(["보유 포지션 없음", "", "", "", "", ""])
    return Table(data, repeatRows=1, colWidths=[28 * mm, 34 * mm, 34 * mm, 48 * mm, 38 * mm, 54 * mm])


def _risk_warning_table(candidates: pd.DataFrame, all_screened: pd.DataFrame, style) -> object:
    """Build dedicated risk warning candidate table."""
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, Table

    headers = ["티커", "리스크 경고", "진입 상태", "점수", "손익비", "스프레드", "제외 사유"]
    fields = ["symbol", "risk_warning_ko", "entry_status_ko", "score", "risk_reward_ratio", "spread_pct", "exclude_reason"]
    data = [headers]
    risk_rows = _risk_rows(candidates, all_screened)
    if not risk_rows.empty:
        for _, row in risk_rows.head(20).iterrows():
            data.append([Paragraph(_fmt(row.get(field, "")), style) for field in fields])
    if len(data) == 1:
        data.append(["리스크 경고 종목 없음", "", "", "", "", "", ""])
    return Table(data, repeatRows=1, colWidths=[22 * mm, 72 * mm, 32 * mm, 18 * mm, 20 * mm, 22 * mm, 78 * mm])


def _model_performance_table(model_performance: pd.DataFrame | None, style) -> object:
    """Build compact strategy model performance table."""
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, Table

    headers = ["모델", "거래 수", "승률", "Profit Factor", "기대값", "Max DD", "상태"]
    fields = ["model_name", "total_trades", "win_rate", "profit_factor", "expectancy", "max_drawdown", "pass_fail_status"]
    data = [headers]
    if model_performance is not None and not model_performance.empty:
        for _, row in model_performance.head(6).iterrows():
            data.append([Paragraph(_fmt(row.get(field, "")), style) for field in fields])
    if len(data) == 1:
        data.append(["모델 성과 데이터 없음", "", "", "", "", "", ""])
    return Table(data, repeatRows=1, colWidths=[68 * mm, 22 * mm, 22 * mm, 30 * mm, 26 * mm, 24 * mm, 48 * mm])


def _key_summary_lines(
    candidates: pd.DataFrame,
    all_screened: pd.DataFrame,
    positions: pd.DataFrame,
    harness_summary: dict[str, Any],
) -> list[str]:
    """Create compact daily KPI summary lines."""
    grade_counts = candidates.get("grade", pd.Series(dtype=str)).fillna("").value_counts()
    risk_count = _risk_rows(candidates, all_screened).shape[0]
    add_count = int((positions.get("add_position_status", pd.Series(dtype=str)) == "add_position_possible").sum())
    warning_fail_count = int(harness_summary.get("warning", 0) or 0) + int(harness_summary.get("fail", 0) or 0)
    return [
        f"전체 분석 종목 수: {len(all_screened)}개",
        f"필터 통과 종목 수: {_passed_filter_count(all_screened)}개",
        f"A등급 후보 수: {int(grade_counts.get('A', 0))}개",
        f"리스크 경고 종목 수: {risk_count}개",
        f"추가 진입 가능 포지션 수: {add_count}개",
        f"하네스 warning/fail 수: {warning_fail_count}개",
    ]


def _universe_summary_lines(candidates: pd.DataFrame, all_screened: pd.DataFrame) -> list[str]:
    """Create universe-level summary lines."""
    if all_screened.empty:
        return ["전체 universe 분석 파일이 없어 요약을 표시할 수 없습니다."]
    excluded_count = len(_excluded_rows(all_screened))
    grade_counts = all_screened.get("grade", pd.Series(dtype=str)).fillna("미분류").value_counts().to_dict()
    sector_counts = candidates.get("sector", pd.Series(dtype=str)).fillna("미분류").value_counts().head(5)
    return [
        f"전체 종목 수: {len(all_screened)}개",
        f"필터 통과 종목 수: {_passed_filter_count(all_screened)}개",
        f"제외 종목 수: {excluded_count}개",
        "등급별 종목 수: " + ", ".join([f"{grade} {count}개" for grade, count in grade_counts.items()]),
        "섹터별 후보 수 요약: " + ", ".join([f"{sector} {count}개" for sector, count in sector_counts.items()]) if not sector_counts.empty else "섹터별 후보 수 요약: 후보 없음",
    ]


def _harness_summary_lines(harness_report: pd.DataFrame, harness_summary: dict[str, Any]) -> list[str]:
    """Create validation harness summary lines."""
    severity_counts = harness_summary.get("severity_counts", {}) if isinstance(harness_summary, dict) else {}
    critical_count = int(severity_counts.get("critical", 0) or 0)
    if not harness_summary and harness_report.empty:
        return ["검증 하네스 결과 파일이 아직 생성되지 않았습니다."]
    return [
        f"전체 검증 수: {harness_summary.get('total_checks', len(harness_report))}",
        f"pass/warning/fail 수: {harness_summary.get('pass', 0)} / {harness_summary.get('warning', 0)} / {harness_summary.get('fail', 0)}",
        f"critical fail 여부: {'있음' if critical_count else '없음'}",
    ]


def _harness_warning_table(harness_report: pd.DataFrame, style) -> object:
    """Build a compact table for major harness warnings and failures."""
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, Table

    headers = ["상태", "카테고리", "검증명", "메시지"]
    fields = ["status", "category", "check_name", "message"]
    data = [headers]
    if not harness_report.empty and "status" in harness_report.columns:
        status = harness_report["status"].astype(str).str.lower()
        issues = harness_report[status.isin(["warning", "fail"])].head(8)
        for _, row in issues.iterrows():
            data.append([Paragraph(_fmt(row.get(field, "")), style) for field in fields])
    if len(data) == 1:
        data.append(["주요 warning 없음", "", "", ""])
    return Table(data, repeatRows=1, colWidths=[24 * mm, 42 * mm, 86 * mm, 110 * mm])


def _research_summary_lines(summary: dict[str, Any]) -> list[str]:
    """Create compact research note summary lines for the PDF report."""
    model_counts = summary.get("related_model_counts", {}) if isinstance(summary, dict) else {}
    if model_counts:
        model_summary = ", ".join([f"{model} {count}개" for model, count in list(model_counts.items())[:5]])
    else:
        model_summary = "등록된 관련 전략 모델 없음"
    return [
        f"등록된 연구 메모 수: {summary.get('total_notes', 0)}개",
        f"검증 대기 아이디어 수: {summary.get('pending_validation', 0)}개",
        f"구현 대기 아이디어 수: {summary.get('planned_ideas', 0)}개",
        f"관련 전략 모델별 아이디어 수: {model_summary}",
        f"주의: {RESEARCH_NOTICE}",
    ]


def _market_summary_lines(candidates: pd.DataFrame) -> list[str]:
    """Create Korean market summary lines."""
    if candidates.empty:
        return ["기본 단기매매 필터를 통과한 후보 종목이 없습니다."]
    sector_counts = candidates["sector"].fillna("미분류").value_counts().head(3)
    grade_counts = candidates["grade"].fillna("D").value_counts().to_dict()
    risk_count = int((candidates.get("risk_warning", pd.Series(dtype=str)).fillna("none") != "none").sum())
    return [
        f"필터 통과 후보 종목 수: {len(candidates)}개",
        f"A등급 후보 수: {grade_counts.get('A', 0)}개",
        "강세 후보 섹터: " + ", ".join([f"{sector}({count})" for sector, count in sector_counts.items()]),
        f"리스크 경고 종목 수: {risk_count}개",
        "시장 해석: 모멘텀 후보를 관찰하되, 손절가와 손익비 기준을 우선 확인합니다.",
    ]


def _news_summary_lines(news: pd.DataFrame) -> list[str]:
    """Create Korean news summary lines."""
    if news.empty:
        return ["샘플 뉴스 데이터가 없습니다."]
    positive = news[news.get("is_positive_news", False) == True].head(5)
    risk = news[news.get("is_risk_news", False) == True].head(5)
    lines = ["긍정 뉴스:"]
    lines.extend([f"- {row.symbol}: {row.headline}" for row in positive.itertuples()])
    if len(lines) == 1:
        lines.append("- 긍정 뉴스 없음")
    lines.append("위험 뉴스:")
    risk_lines = [f"- {row.symbol}: {row.headline}" for row in risk.itertuples()]
    lines.extend(risk_lines if risk_lines else ["- 위험 뉴스 없음"])
    return lines


def _generate_fallback_pdf(
    candidates: pd.DataFrame,
    position_recommendations: pd.DataFrame,
    classified_news: pd.DataFrame,
    output_path: Path,
    model_performance: pd.DataFrame | None = None,
) -> None:
    """Generate fallback PDF with matplotlib when possible, then minimal ASCII PDF."""
    try:
        _generate_matplotlib_pdf(candidates, position_recommendations, classified_news, output_path, model_performance)
    except Exception:
        _generate_minimal_ascii_pdf(candidates, position_recommendations, classified_news, output_path)


def _generate_matplotlib_pdf(
    candidates: pd.DataFrame,
    position_recommendations: pd.DataFrame,
    classified_news: pd.DataFrame,
    output_path: Path,
    model_performance: pd.DataFrame | None = None,
) -> None:
    """Generate a simple Korean PDF using matplotlib if ReportLab is unavailable."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    from matplotlib.font_manager import FontProperties

    font_path = next((path for path in find_korean_font_candidates() if path.exists()), None)
    font_prop = FontProperties(fname=str(font_path)) if font_path else FontProperties()
    lines = _fallback_report_lines(candidates, position_recommendations, classified_news, model_performance)

    with PdfPages(output_path) as pdf:
        for page_start in range(0, len(lines), 42):
            fig = plt.figure(figsize=(11.69, 8.27))
            fig.text(0.05, 0.95, "해외주식 단기매매 의사결정 지원 리포트", fontproperties=font_prop, fontsize=16)
            y = 0.9
            for line in lines[page_start : page_start + 42]:
                fig.text(0.05, y, line, fontproperties=font_prop, fontsize=9)
                y -= 0.02
            pdf.savefig(fig, bbox_inches="tight")
            plt.close(fig)


def _fallback_report_lines(
    candidates: pd.DataFrame,
    position_recommendations: pd.DataFrame,
    classified_news: pd.DataFrame,
    model_performance: pd.DataFrame | None = None,
) -> list[str]:
    """Create plain Korean lines for fallback PDFs."""
    candidates_ko = enrich_candidate_display(candidates)
    positions_ko = enrich_position_display(position_recommendations)
    all_screened = enrich_candidate_display(_safe_read_csv(ALL_SCREENED_STOCKS_PATH))
    harness_report = _safe_read_csv(HARNESS_REPORT_PATH)
    harness_summary = _safe_read_json(HARNESS_SUMMARY_PATH)
    lines = [
        f"생성일: {datetime.now():%Y-%m-%d %H:%M}",
        "부제: 시장 데이터 기반 후보 종목·전략 모델·진입가·손절가·익절가·리스크 요약",
        f"투자 유의사항: {INVESTMENT_NOTICE}",
        "",
        "1. 오늘의 핵심 요약",
        *_key_summary_lines(candidates_ko, all_screened, positions_ko, harness_summary),
        "",
        "2. 전체 universe 분석 요약",
        *_universe_summary_lines(candidates_ko, all_screened),
        "",
        "3. 단기매매 후보 TOP 10",
    ]
    if candidates_ko.empty:
        lines.append("- 후보 없음")
    else:
        for _, row in candidates_ko.head(10).iterrows():
            lines.extend(
                textwrap.wrap(
                    f"- {row.get('symbol')}: 점수 {row.get('total_score')}, 등급 {row.get('grade')} "
                    f"({row.get('grade_description_ko')}), 모델 {row.get('best_model')}, 진입 {row.get('entry_candidate_price')}, "
                    f"손절 {row.get('recommended_stop_loss')}, 1차 익절 {row.get('take_profit_1')}, "
                    f"2차 익절 {row.get('take_profit_2')}, 손익비 {row.get('risk_reward_ratio')}, "
                    f"상태 {row.get('entry_status_ko')}",
                    width=95,
                )
            )
    lines.extend(["", "4. 전략 모델 성과 요약"])
    if model_performance is None or model_performance.empty:
        lines.append("- 모델 성과 데이터 없음")
    else:
        for _, row in model_performance.head(6).iterrows():
            lines.append(
                f"- {row.get('model_name')}: 거래 {row.get('total_trades')}, 승률 {row.get('win_rate')}, "
                f"PF {row.get('profit_factor')}, 기대값 {row.get('expectancy')}, MDD {row.get('max_drawdown')}, "
                f"상태 {row.get('pass_fail_status')}"
            )
    lines.extend(["", "5. 진입·손절·익절 추천 요약"])
    if candidates_ko.empty:
        lines.append("- 후보 없음")
    else:
        for _, row in candidates_ko.head(10).iterrows():
            hold_text = "손익비 부족 시 진입 보류 검토" if pd.to_numeric(row.get("risk_reward_ratio", 0), errors="coerce") < 1.5 else row.get("risk_warning_ko")
            lines.append(
                f"- {row.get('symbol')}: {row.get('entry_status_ko')}, 손절 근거 {row.get('stop_loss_reason')}, "
                f"익절 계획 {row.get('take_profit_reason')}, 손익비 {row.get('risk_reward_ratio')}, {hold_text}"
            )
    lines.extend(["", "6. 추가 진입 및 비중 조절 추천"])
    if positions_ko.empty:
        lines.append("- 보유 포지션 없음")
    else:
        for _, row in positions_ko.iterrows():
            lines.append(
                f"- {row.get('symbol')}: 추가 진입 판단 {row.get('add_position_status_ko')}, "
                f"권장 추가 비중 {row.get('recommended_add_size_pct')}, 추가 후 리스크 {row.get('risk_after_add_position')}"
            )
    lines.extend(["", "7. 리스크 경고 종목"])
    risk_rows = _risk_rows(candidates_ko, all_screened)
    if risk_rows.empty:
        lines.append("- 리스크 경고 종목 없음")
    else:
        for _, row in risk_rows.head(20).iterrows():
            lines.append(f"- {row.get('symbol')}: {row.get('risk_warning_ko')}; 제외 사유 {row.get('exclude_reason', '')}")
    lines.extend(["", "8. 주요 뉴스 요약", *_news_summary_lines(classified_news)])
    lines.extend(["", "9. 검증 하네스 결과", *_harness_summary_lines(harness_report, harness_summary)])
    lines.extend(["", "10. 전략 연구 메모 요약", *_research_summary_lines(research_summary)])
    lines.extend(["", "11. 투자 유의사항", INVESTMENT_NOTICE])
    return lines


def _generate_minimal_ascii_pdf(
    candidates: pd.DataFrame,
    position_recommendations: pd.DataFrame,
    classified_news: pd.DataFrame,
    output_path: Path,
) -> None:
    """Generate a tiny valid ASCII PDF as the last fallback."""
    lines = [
        "Korean report fallback",
        f"Generated: {datetime.now():%Y-%m-%d %H:%M}",
        "This system is not automated trading and does not execute orders.",
        f"Candidate count: {len(candidates)}",
        f"Position count: {len(position_recommendations)}",
        f"News count: {len(classified_news)}",
    ]
    stream_lines = [f"({_escape_pdf_text(line)}) Tj 0 -14 Td" for line in lines]
    stream = "BT /F1 10 Tf 40 760 Td " + " ".join(stream_lines) + " ET"
    objects = [
        "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj",
        "2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj",
        "3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        "/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj",
        "4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj",
        f"5 0 obj << /Length {len(stream)} >> stream\n{stream}\nendstream endobj",
    ]
    pdf = "%PDF-1.4\n"
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf.encode("latin-1")))
        pdf += obj + "\n"
    xref_offset = len(pdf.encode("latin-1"))
    pdf += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"
    for offset in offsets[1:]:
        pdf += f"{offset:010d} 00000 n \n"
    pdf += f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF"
    output_path.write_bytes(pdf.encode("latin-1", errors="ignore"))


def _safe_read_csv(path: Path) -> pd.DataFrame:
    """Read a CSV artifact if present, returning an empty frame on failure."""
    if not path.exists():
        return pd.DataFrame()
    try:
        return pd.read_csv(path)
    except Exception:
        return pd.DataFrame()


def _safe_read_json(path: Path) -> dict[str, Any]:
    """Read a JSON artifact if present, returning an empty dict on failure."""
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _sort_by_score(df: pd.DataFrame) -> pd.DataFrame:
    """Sort rows by score descending when the score column is available."""
    if df.empty or "score" not in df.columns:
        return df
    result = df.copy()
    result["_score_numeric"] = pd.to_numeric(result["score"], errors="coerce").fillna(0)
    return result.sort_values("_score_numeric", ascending=False).drop(columns=["_score_numeric"])


def _passed_filter_count(df: pd.DataFrame) -> int:
    """Count bool-like passed filter rows."""
    if df.empty or "passed_filter" not in df.columns:
        return 0
    return int(df["passed_filter"].astype(str).str.lower().isin(["true", "1", "yes"]).sum())


def _risk_rows(candidates: pd.DataFrame, all_screened: pd.DataFrame) -> pd.DataFrame:
    """Return candidate or universe rows carrying risk warnings or exclusion reasons."""
    frames = []
    if not candidates.empty:
        frames.append(candidates[_has_risk_warning(candidates)])
    if not all_screened.empty:
        frames.append(all_screened[_has_risk_warning(all_screened) | _has_exclude_reason(all_screened)])
    if not frames:
        return pd.DataFrame()
    combined = pd.concat(frames, ignore_index=True, sort=False)
    if "symbol" in combined.columns:
        combined = combined.drop_duplicates(subset=["symbol"], keep="first")
    return enrich_candidate_display(combined)


def _excluded_rows(all_screened: pd.DataFrame) -> pd.DataFrame:
    """Return universe rows that did not pass the basic screening filter."""
    if all_screened.empty:
        return pd.DataFrame()
    if "passed_filter" in all_screened.columns:
        return all_screened[~all_screened["passed_filter"].astype(str).str.lower().isin(["true", "1", "yes"])]
    return all_screened[_has_exclude_reason(all_screened)]


def _has_risk_warning(df: pd.DataFrame) -> pd.Series:
    """Return a mask for non-empty risk_warning values."""
    if "risk_warning" not in df.columns:
        return pd.Series(False, index=df.index)
    risk = df["risk_warning"].fillna("").astype(str).str.strip().str.lower()
    return (risk != "") & (risk != "none") & (risk != "nan")


def _has_exclude_reason(df: pd.DataFrame) -> pd.Series:
    """Return a mask for non-empty exclude_reason values."""
    if "exclude_reason" not in df.columns:
        return pd.Series(False, index=df.index)
    reason = df["exclude_reason"].fillna("").astype(str).str.strip().str.lower()
    return (reason != "") & (reason != "nan")


def _fmt(value: object) -> str:
    """Format values for report tables."""
    if pd.isna(value):
        return ""
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


def _escape_pdf_text(value: object) -> str:
    """Escape text for the minimal fallback PDF stream."""
    return str(value).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
