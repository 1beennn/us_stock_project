"""Price and position data loading utilities."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .config import REAL_PRICES_PATH, SAMPLE_POSITIONS_PATH, SAMPLE_PRICES_PATH


PRICE_COLUMNS = [
    "symbol",
    "datetime",
    "open",
    "high",
    "low",
    "close",
    "volume",
    "pre_market_volume",
    "pre_market_gap_pct",
    "bid",
    "ask",
    "sector",
]

POSITION_COLUMNS = [
    "symbol",
    "entry_price",
    "current_price",
    "quantity",
    "stop_loss",
    "take_profit_1",
    "take_profit_2",
    "entry_time",
    "position_status",
]


@dataclass
class CsvMarketDataLoader:
    """Load user-provided or sample price data and position data from CSV files."""

    price_path: Path = SAMPLE_PRICES_PATH
    real_price_path: Path = REAL_PRICES_PATH
    position_path: Path = SAMPLE_POSITIONS_PATH

    def ensure_sample_files(self) -> None:
        """Create deterministic sample files when they are missing."""
        self.price_path.parent.mkdir(parents=True, exist_ok=True)
        self.position_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.price_path.exists():
            create_sample_prices(self.price_path)
        if not self.position_path.exists():
            create_sample_positions(self.position_path)

    def load_prices(self) -> pd.DataFrame:
        """Load price data and normalize dtypes."""
        active_price_path = self.get_active_price_path()
        if not active_price_path.exists() and active_price_path == self.price_path:
            create_sample_prices(self.price_path)
        df = pd.read_csv(active_price_path)
        if df.empty:
            return pd.DataFrame(columns=PRICE_COLUMNS)
        df = df.reindex(columns=PRICE_COLUMNS)
        df["datetime"] = pd.to_datetime(df["datetime"], errors="coerce")
        numeric_cols = [
            "open",
            "high",
            "low",
            "close",
            "volume",
            "pre_market_volume",
            "pre_market_gap_pct",
            "bid",
            "ask",
        ]
        for col in numeric_cols:
            df[col] = pd.to_numeric(df[col], errors="coerce")
        return df.dropna(subset=["symbol", "datetime", "close"]).reset_index(drop=True)

    def get_active_price_path(self) -> Path:
        """Return real_prices.csv when present, otherwise the sample price path."""
        return self.real_price_path if self.real_price_path.exists() else self.price_path

    def get_price_data_source_label(self) -> str:
        """Return a Korean label for the active price data source."""
        return "실제 사용자 입력 데이터 사용 중" if self.real_price_path.exists() else "샘플 데이터 사용 중"

    def is_using_real_prices(self) -> bool:
        """Return whether real_prices.csv is currently used for price data."""
        return self.real_price_path.exists()

    def load_positions(self) -> pd.DataFrame:
        """Load current position data."""
        if not self.position_path.exists():
            create_sample_positions(self.position_path)
        df = pd.read_csv(self.position_path)
        if df.empty:
            return pd.DataFrame(columns=POSITION_COLUMNS)
        df = df.reindex(columns=POSITION_COLUMNS)
        df["entry_time"] = pd.to_datetime(df["entry_time"], errors="coerce")
        for col in [
            "entry_price",
            "current_price",
            "quantity",
            "stop_loss",
            "take_profit_1",
            "take_profit_2",
        ]:
            df[col] = pd.to_numeric(df[col], errors="coerce")
        return df.dropna(subset=["symbol"]).reset_index(drop=True)


def create_sample_prices(path: Path) -> pd.DataFrame:
    """Create sample intraday-like OHLCV data for common U.S. tickers.

    샘플 데이터는 일부 종목이 후보 필터를 통과하도록 거래량, 갭, 스프레드,
    가격 흐름을 의도적으로 다르게 구성한다.
    """
    rng = np.random.default_rng(42)
    symbols = {
        "NVDA": ("Technology", 890.0, 5.2, 3_800_000),
        "TSLA": ("Consumer Cyclical", 184.0, 4.1, 4_600_000),
        "AMD": ("Semiconductor", 162.0, 3.4, 3_300_000),
        "AAPL": ("Technology", 191.0, 1.2, 1_100_000),
        "MSFT": ("Technology", 424.0, 0.8, 900_000),
        "META": ("Communication Services", 502.0, 2.9, 1_600_000),
        "PLTR": ("Software", 24.0, 7.4, 8_200_000),
        "SMCI": ("Technology", 930.0, 11.6, 900_000),
        "COIN": ("Financial Services", 236.0, 5.8, 2_700_000),
        "MSTR": ("Technology", 1320.0, 8.5, 420_000),
    }
    datetimes = pd.date_range("2026-04-29 09:30", periods=36, freq="30min")
    rows: list[dict[str, object]] = []

    for symbol, (sector, start_price, gap_pct, base_volume) in symbols.items():
        price = start_price
        trend = 0.0025 if gap_pct >= 3 else 0.0006
        for i, dt in enumerate(datetimes):
            noise = rng.normal(0, 0.006)
            drift = trend + (0.003 if i > 26 and symbol in {"NVDA", "AMD", "PLTR", "COIN"} else 0)
            open_price = price
            close_price = max(1.0, open_price * (1 + drift + noise))
            high_price = max(open_price, close_price) * (1 + abs(rng.normal(0.004, 0.002)))
            low_price = min(open_price, close_price) * (1 - abs(rng.normal(0.004, 0.002)))
            volume_multiplier = 1 + (i / len(datetimes)) * (1.6 if gap_pct >= 3 else 0.3)
            if i > 28 and symbol in {"NVDA", "TSLA", "AMD", "PLTR", "COIN", "SMCI", "MSTR"}:
                volume_multiplier *= 2.2
            volume = int(base_volume * volume_multiplier * (1 + rng.normal(0, 0.08)))
            pre_market_volume = int(base_volume * (0.2 + max(gap_pct, 0) / 30))
            spread_pct = 0.12 if symbol in {"NVDA", "TSLA", "AMD", "PLTR", "COIN"} else 0.35
            if symbol == "SMCI":
                spread_pct = 0.62
            bid = close_price * (1 - spread_pct / 200)
            ask = close_price * (1 + spread_pct / 200)
            rows.append(
                {
                    "symbol": symbol,
                    "datetime": dt,
                    "open": round(open_price, 2),
                    "high": round(high_price, 2),
                    "low": round(low_price, 2),
                    "close": round(close_price, 2),
                    "volume": max(volume, 1),
                    "pre_market_volume": pre_market_volume,
                    "pre_market_gap_pct": gap_pct,
                    "bid": round(bid, 2),
                    "ask": round(ask, 2),
                    "sector": sector,
                }
            )
            price = close_price

    df = pd.DataFrame(rows, columns=PRICE_COLUMNS)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return df


def create_sample_positions(path: Path) -> pd.DataFrame:
    """Create sample open positions for position management logic."""
    rows = [
        {
            "symbol": "NVDA",
            "entry_price": 902.0,
            "current_price": 925.0,
            "quantity": 10,
            "stop_loss": 889.0,
            "take_profit_1": 928.0,
            "take_profit_2": 954.0,
            "entry_time": "2026-04-29 10:00:00",
            "position_status": "open",
        },
        {
            "symbol": "TSLA",
            "entry_price": 190.0,
            "current_price": 184.0,
            "quantity": 30,
            "stop_loss": 181.0,
            "take_profit_1": 199.0,
            "take_profit_2": 208.0,
            "entry_time": "2026-04-29 10:30:00",
            "position_status": "open",
        },
        {
            "symbol": "PLTR",
            "entry_price": 24.5,
            "current_price": 26.2,
            "quantity": 120,
            "stop_loss": 23.7,
            "take_profit_1": 25.3,
            "take_profit_2": 26.1,
            "entry_time": "2026-04-29 11:00:00",
            "position_status": "partial_profit_taken",
        },
    ]
    df = pd.DataFrame(rows, columns=POSITION_COLUMNS)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return df
