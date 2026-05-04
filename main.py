"""Run the MVP analysis pipeline.

This script intentionally does not implement order execution, broker API calls,
or automated trading. It only produces analysis outputs and reports.
"""

from __future__ import annotations

import shutil

from src.backtester import run_simple_backtest
from src.config import (
    CANDIDATE_STOCKS_PATH,
    DAILY_REPORT_PATH,
    LOG_DIR,
    POSITION_RECOMMENDATIONS_PATH,
    SCORED_CANDIDATES_PATH,
    ensure_project_directories,
)
from src.data_loader import CsvMarketDataLoader
from src.entry_recommender import recommend_entries
from src.exit_recommender import add_exit_recommendations
from src.indicators import add_all_indicators
from src.news_classifier import aggregate_news_features, classify_news
from src.news_loader import CsvNewsLoader
from src.output_validator import validate_scored_candidates
from src.performance_analyzer import analyze_model_performance
from src.position_manager import manage_positions
from src.report_generator import generate_daily_market_report
from src.risk_manager import apply_risk_management
from src.scoring_model import score_candidates
from src.stock_filter import filter_candidates
from src.strategy_models import add_best_strategy_model
from src.universe_manager import screen_universe
from src.utils import setup_logging


def main() -> None:
    """Execute the full decision-support pipeline."""
    ensure_project_directories()
    logger = setup_logging(LOG_DIR / "pipeline.log")
    logger.info("해외주식 단기매매 의사결정 지원 MVP 파이프라인 시작")

    market_loader = CsvMarketDataLoader()
    news_loader = CsvNewsLoader()
    market_loader.ensure_sample_files()
    news_loader.ensure_sample_file()

    logger.info("샘플 가격, 뉴스, 포지션 데이터 로드")
    prices = market_loader.load_prices()
    news = news_loader.load_news()
    positions = market_loader.load_positions()

    logger.info("기술적 지표 계산")
    enriched_prices = add_all_indicators(prices)

    logger.info("후보 종목 필터링")
    candidates = filter_candidates(enriched_prices)
    CANDIDATE_STOCKS_PATH.parent.mkdir(parents=True, exist_ok=True)
    candidates.to_csv(CANDIDATE_STOCKS_PATH, index=False)

    logger.info("뉴스 분류 및 요약")
    classified_news = classify_news(news)
    news_features = aggregate_news_features(classified_news)

    logger.info("후보 종목 점수화")
    scored = score_candidates(candidates, news_features)

    logger.info("진입가, 손절가, 익절가 추천 생성")
    entries = recommend_entries(scored)
    exits = add_exit_recommendations(entries)

    logger.info("전략 모델 비교 평가")
    model_ranked = add_best_strategy_model(exits)

    logger.info("리스크 관리 검증")
    final_candidates = apply_risk_management(model_ranked)
    validate_scored_candidates(final_candidates, logger)
    final_candidates.to_csv(SCORED_CANDIDATES_PATH, index=False)

    logger.info("전체 universe 스크리닝 결과 저장")
    screen_universe(enriched_prices, final_candidates)

    logger.info("보유 포지션 및 추가 진입 추천 점검")
    position_recommendations = manage_positions(positions, enriched_prices, news_features)
    position_recommendations.to_csv(POSITION_RECOMMENDATIONS_PATH, index=False)

    logger.info("단순 백테스트 구조 실행")
    backtest_metrics = run_simple_backtest(enriched_prices, final_candidates)

    logger.info("전략 모델별 성과 요약 저장")
    model_performance = analyze_model_performance(enriched_prices, final_candidates)

    logger.info("PDF 시장 리포트 생성")
    report_path = generate_daily_market_report(
        final_candidates,
        position_recommendations,
        classified_news,
        DAILY_REPORT_PATH,
        model_performance=model_performance,
    )

    # outputs/reports 폴더에도 PDF 복사본을 남긴다.
    try:
        output_report = report_path.parents[2] / "outputs" / "reports" / report_path.name
        output_report.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(report_path, output_report)
    except Exception as exc:
        logger.warning("outputs 폴더로 PDF 복사본을 저장하지 못했습니다: %s", exc)

    _print_summary(final_candidates, position_recommendations, backtest_metrics, report_path)
    logger.info("파이프라인 실행 완료")


def _print_summary(final_candidates, position_recommendations, backtest_metrics, report_path) -> None:
    """Print a compact Korean execution summary."""
    latest_count = len(final_candidates)
    a_grade_count = int((final_candidates.get("grade", []) == "A").sum()) if latest_count else 0
    add_possible_count = (
        int((position_recommendations.get("add_position_status", []) == "add_position_possible").sum())
        if not position_recommendations.empty
        else 0
    )
    top_symbols = (
        ", ".join(final_candidates.head(5)["symbol"].tolist()) if not final_candidates.empty else "없음"
    )
    print("\n해외주식 단기매매 의사결정 지원 시스템")
    print("주문 실행 기능: 설계상 비활성화")
    print("자동매매 기능: 포함하지 않음")
    print(f"생성된 후보 종목 수: {latest_count}")
    print(f"A등급 후보 수: {a_grade_count}")
    print(f"주요 후보 종목: {top_symbols}")
    print(f"추가 진입 가능 포지션 수: {add_possible_count}")
    print(f"백테스트 요약: {_format_backtest_metrics_ko(backtest_metrics)}")
    print(f"후보 종목 CSV: {SCORED_CANDIDATES_PATH}")
    print(f"포지션 추천 CSV: {POSITION_RECOMMENDATIONS_PATH}")
    print(f"PDF 리포트: {report_path}")


def _format_backtest_metrics_ko(metrics: dict[str, float]) -> dict[str, float]:
    """Return Korean labels for console backtest metrics."""
    label_map = {
        "total_trades": "총 거래 수",
        "win_rate": "승률(%)",
        "average_return": "평균 수익률(%)",
        "average_win": "평균 이익(%)",
        "average_loss": "평균 손실(%)",
        "profit_factor": "손익비 계수",
        "max_drawdown": "최대 낙폭(%)",
        "average_r_multiple": "평균 R 배수",
        "consecutive_losses": "최대 연속 손실",
        "expectancy": "기대값(%)",
    }
    return {label_map.get(key, key): value for key, value in metrics.items()}


if __name__ == "__main__":
    main()
