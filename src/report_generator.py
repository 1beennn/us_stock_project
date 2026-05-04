"""Daily Korean PDF report generation."""

from __future__ import annotations

import textwrap
from datetime import datetime
from os import environ
from pathlib import Path

import pandas as pd

from .config import DAILY_REPORT_PATH, OUTPUT_REPORT_DIR
from .display import enrich_candidate_display, enrich_position_display


INVESTMENT_NOTICE = (
    "본 리포트는 투자 권유나 수익 보장을 목적으로 하지 않습니다. "
    "모든 투자 판단과 책임은 사용자 본인에게 있으며, 본 시스템은 데이터 기반 참고 정보를 "
    "제공하는 의사결정 보조 도구입니다. 실제 매수·매도 주문은 사용자가 직접 판단해야 하며, "
    "자동매매 기능은 포함되어 있지 않습니다."
)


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
    story = []
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")

    story.append(Paragraph("해외주식 단기매매 의사결정 지원 리포트", styles["KoTitle"]))
    story.append(Spacer(1, 6))
    story.append(
        Paragraph("시장 데이터 기반 후보 종목·진입가·손절가·익절가·리스크 요약", styles["KoSubtitle"])
    )
    story.append(Spacer(1, 8))
    story.append(Paragraph(f"생성일: {generated_at}", styles["KoBody"]))
    story.append(Paragraph(f"투자 유의사항: {INVESTMENT_NOTICE}", styles["KoBody"]))
    story.append(Spacer(1, 12))

    story.append(Paragraph("1. 오늘의 시장 요약", styles["KoHeading"]))
    for line in _market_summary_lines(candidates_ko):
        story.append(Paragraph(line, styles["KoBody"]))

    story.append(Paragraph("2. 주요 뉴스 요약", styles["KoHeading"]))
    for line in _news_summary_lines(classified_news):
        story.append(Paragraph(line, styles["KoSmall"]))

    story.append(Paragraph("3. 단기매매 후보 TOP 10", styles["KoHeading"]))
    story.append(_candidate_table(candidates_ko, styles["KoSmall"]))
    story.append(PageBreak())

    story.append(Paragraph("4. 진입·손절·익절 추천", styles["KoHeading"]))
    story.append(_entry_exit_table(candidates_ko, styles["KoSmall"]))

    story.append(Paragraph("5. 추가 진입 및 비중 조절 추천", styles["KoHeading"]))
    story.append(_position_table(positions_ko, styles["KoSmall"]))

    story.append(Paragraph("6. 리스크 경고 종목", styles["KoHeading"]))
    story.append(_risk_warning_table(candidates_ko, styles["KoSmall"]))

    story.append(Paragraph("7. 전략 모델 성과 요약", styles["KoHeading"]))
    story.append(_model_performance_table(model_performance, styles["KoSmall"]))

    story.append(Paragraph("8. 투자 유의사항", styles["KoHeading"]))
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

    headers = ["티커", "점수", "등급", "등급 설명", "현재가", "진입 상태", "리스크 경고"]
    fields = ["symbol", "total_score", "grade", "grade_description_ko", "close", "entry_status_ko", "risk_warning_ko"]
    data = [headers]
    top = candidates.head(10) if not candidates.empty else pd.DataFrame(columns=fields)
    for _, row in top.iterrows():
        data.append([Paragraph(_fmt(row.get(field, "")), style) for field in fields])
    if len(data) == 1:
        data.append(["후보 없음", "", "", "", "", "", ""])
    return Table(data, repeatRows=1, colWidths=[20 * mm, 18 * mm, 16 * mm, 36 * mm, 24 * mm, 30 * mm, 110 * mm])


def _entry_exit_table(candidates: pd.DataFrame, style) -> object:
    """Build entry, stop, take-profit, and R/R table."""
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, Table

    headers = ["티커", "진입 후보가", "추천 손절가", "1차 익절가", "2차 익절가", "손익비", "진입 상태"]
    fields = [
        "symbol",
        "entry_candidate_price",
        "recommended_stop_loss",
        "take_profit_1",
        "take_profit_2",
        "risk_reward_ratio",
        "entry_status_ko",
    ]
    data = [headers]
    top = candidates.head(10) if not candidates.empty else pd.DataFrame(columns=fields)
    for _, row in top.iterrows():
        data.append([Paragraph(_fmt(row.get(field, "")), style) for field in fields])
    if len(data) == 1:
        data.append(["후보 없음", "", "", "", "", "", ""])
    return Table(data, repeatRows=1, colWidths=[28 * mm, 36 * mm, 36 * mm, 36 * mm, 36 * mm, 26 * mm, 42 * mm])


def _position_table(positions: pd.DataFrame, style) -> object:
    """Build add-position and exposure table."""
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, Table

    headers = ["티커", "진입가", "현재가", "미실현 수익률", "추가 진입 점수", "추가 진입 판단", "권장 추가 비중", "추가 후 리스크"]
    fields = [
        "symbol",
        "entry_price",
        "current_price",
        "unrealized_return_pct",
        "add_position_score",
        "add_position_status_ko",
        "recommended_add_size_pct",
        "risk_after_add_position",
    ]
    data = [headers]
    if not positions.empty:
        for _, row in positions.iterrows():
            data.append([Paragraph(_fmt(row.get(field, "")), style) for field in fields])
    if len(data) == 1:
        data.append(["보유 포지션 없음", "", "", "", "", "", "", ""])
    return Table(data, repeatRows=1, colWidths=[24 * mm, 28 * mm, 28 * mm, 32 * mm, 32 * mm, 42 * mm, 34 * mm, 34 * mm])


def _risk_warning_table(candidates: pd.DataFrame, style) -> object:
    """Build dedicated risk warning candidate table."""
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, Table

    headers = ["티커", "진입 상태", "거래 검토", "과열 경고", "리스크 경고"]
    fields = ["symbol", "entry_status_ko", "trade_allowed_ko", "overheat_warning_ko", "risk_warning_ko"]
    data = [headers]
    if not candidates.empty:
        risk_rows = candidates[
            (candidates.get("risk_warning", "none") != "none")
            | (candidates.get("trade_allowed", True) == False)
            | (candidates.get("overheat_warning", False) == True)
        ]
        for _, row in risk_rows.head(20).iterrows():
            data.append([Paragraph(_fmt(row.get(field, "")), style) for field in fields])
    if len(data) == 1:
        data.append(["리스크 경고 종목 없음", "", "", "", ""])
    return Table(data, repeatRows=1, colWidths=[24 * mm, 34 * mm, 34 * mm, 34 * mm, 132 * mm])


def _model_performance_table(model_performance: pd.DataFrame | None, style) -> object:
    """Build compact strategy model performance table."""
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, Table

    headers = ["모델", "거래 수", "승률", "Profit Factor", "기대값", "상태"]
    fields = ["model_name", "total_trades", "win_rate", "profit_factor", "expectancy", "pass_fail_status"]
    data = [headers]
    if model_performance is not None and not model_performance.empty:
        for _, row in model_performance.head(6).iterrows():
            data.append([Paragraph(_fmt(row.get(field, "")), style) for field in fields])
    if len(data) == 1:
        data.append(["모델 성과 데이터 없음", "", "", "", "", ""])
    return Table(data, repeatRows=1, colWidths=[72 * mm, 22 * mm, 24 * mm, 32 * mm, 26 * mm, 46 * mm])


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
    lines = [
        f"생성일: {datetime.now():%Y-%m-%d %H:%M}",
        "부제: 시장 데이터 기반 후보 종목·진입가·손절가·익절가·리스크 요약",
        f"투자 유의사항: {INVESTMENT_NOTICE}",
        "",
        "1. 오늘의 시장 요약",
        *_market_summary_lines(candidates_ko),
        "",
        "2. 주요 뉴스 요약",
        *_news_summary_lines(classified_news),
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
                    f"({row.get('grade_description_ko')}), 진입 {row.get('entry_candidate_price')}, "
                    f"손절 {row.get('recommended_stop_loss')}, 1차 익절 {row.get('take_profit_1')}, "
                    f"2차 익절 {row.get('take_profit_2')}, 손익비 {row.get('risk_reward_ratio')}, "
                    f"상태 {row.get('entry_status_ko')}",
                    width=95,
                )
            )
    lines.extend(["", "5. 추가 진입 및 비중 조절 추천"])
    if positions_ko.empty:
        lines.append("- 보유 포지션 없음")
    else:
        for _, row in positions_ko.iterrows():
            lines.append(
                f"- {row.get('symbol')}: 추가 진입 판단 {row.get('add_position_status_ko')}, "
                f"권장 추가 비중 {row.get('recommended_add_size_pct')}, 추가 후 리스크 {row.get('risk_after_add_position')}"
            )
    lines.extend(["", "6. 리스크 경고 종목"])
    if candidates_ko.empty:
        lines.append("- 리스크 경고 종목 없음")
    else:
        for _, row in candidates_ko.iterrows():
            if row.get("risk_warning", "none") != "none" or not bool(row.get("trade_allowed", True)):
                lines.append(f"- {row.get('symbol')}: {row.get('risk_warning_ko')}")
    lines.extend(["", "7. 전략 모델 성과 요약"])
    if model_performance is None or model_performance.empty:
        lines.append("- 모델 성과 데이터 없음")
    else:
        for _, row in model_performance.head(6).iterrows():
            lines.append(
                f"- {row.get('model_name')}: 거래 {row.get('total_trades')}, 승률 {row.get('win_rate')}, "
                f"PF {row.get('profit_factor')}, 기대값 {row.get('expectancy')}, 상태 {row.get('pass_fail_status')}"
            )
    lines.extend(["", "8. 투자 유의사항", INVESTMENT_NOTICE])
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
