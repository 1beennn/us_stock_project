"""Project configuration values.

이 파일에는 경로, 필터 기준, 리스크 관리 기준처럼 프로젝트 전체에서
공유하는 설정값을 모아둔다.
"""

from __future__ import annotations

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
DATA_REPORT_DIR = DATA_DIR / "reports"

OUTPUT_DIR = PROJECT_ROOT / "outputs"
LOG_DIR = OUTPUT_DIR / "logs"
CHART_DIR = OUTPUT_DIR / "charts"
OUTPUT_REPORT_DIR = OUTPUT_DIR / "reports"

SAMPLE_PRICES_PATH = RAW_DATA_DIR / "sample_prices.csv"
REAL_PRICES_PATH = RAW_DATA_DIR / "real_prices.csv"
SAMPLE_NEWS_PATH = RAW_DATA_DIR / "sample_news.csv"
SAMPLE_POSITIONS_PATH = RAW_DATA_DIR / "sample_positions.csv"

CANDIDATE_STOCKS_PATH = PROCESSED_DATA_DIR / "candidate_stocks.csv"
SCORED_CANDIDATES_PATH = PROCESSED_DATA_DIR / "scored_candidates.csv"
POSITION_RECOMMENDATIONS_PATH = PROCESSED_DATA_DIR / "position_recommendations.csv"
ALL_SCREENED_STOCKS_PATH = PROCESSED_DATA_DIR / "all_screened_stocks.csv"
MODEL_PERFORMANCE_SUMMARY_PATH = PROCESSED_DATA_DIR / "model_performance_summary.csv"
DAILY_REPORT_PATH = DATA_REPORT_DIR / "daily_market_report.pdf"

TRADE_JOURNAL_PATH = DATA_DIR / "processed" / "trade_journal.csv"


# 후보 필터 기준
MIN_PRICE = 5.0
MIN_DOLLAR_VOLUME = 50_000_000
MIN_RVOL = 2.0
MAX_SPREAD_PCT = 0.5
MIN_PRE_MARKET_GAP_PCT = 3.0
OVERHEATED_GAP_PCT = 20.0


# 리스크 관리 기준
DEFAULT_ACCOUNT_EQUITY = 100_000.0
RISK_PER_TRADE_PCT = 0.01
MAX_DAILY_LOSS_PCT = 0.03
MAX_POSITION_VALUE_PCT = 0.25
MAX_STOP_LOSS_PCT = 7.0


NEWS_RISK_CATEGORIES = {
    "dilution",
    "investigation",
    "sec_filing_negative",
    "bankruptcy",
    "delisting",
    "accounting_issue",
}

NEWS_POSITIVE_CATEGORIES = {
    "earnings",
    "contract",
    "fda",
    "ai",
    "semiconductor",
    "analyst_rating",
}

MARKET_THEMES = {"ai", "semiconductor", "contract", "earnings", "fda"}


def ensure_project_directories() -> None:
    """Create required data and output directories if they are missing."""
    for path in [
        RAW_DATA_DIR,
        PROCESSED_DATA_DIR,
        DATA_REPORT_DIR,
        LOG_DIR,
        CHART_DIR,
        OUTPUT_REPORT_DIR,
    ]:
        path.mkdir(parents=True, exist_ok=True)
