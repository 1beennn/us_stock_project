"""News data loading utilities."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .config import SAMPLE_NEWS_PATH


NEWS_COLUMNS = [
    "datetime",
    "symbol",
    "headline",
    "source",
    "url",
    "category",
    "sentiment",
]


class NewsDataInterface(ABC):
    """Interface for future news APIs."""

    @abstractmethod
    def load_news(self) -> pd.DataFrame:
        """Load news data."""
        raise NotImplementedError


@dataclass
class CsvNewsLoader(NewsDataInterface):
    """Load news from a CSV file."""

    news_path: Path = SAMPLE_NEWS_PATH

    def ensure_sample_file(self) -> None:
        """Create sample news when it is missing."""
        if not self.news_path.exists():
            create_sample_news(self.news_path)

    def load_news(self) -> pd.DataFrame:
        """Load and normalize sample news data."""
        if not self.news_path.exists():
            create_sample_news(self.news_path)
        df = pd.read_csv(self.news_path)
        if df.empty:
            return pd.DataFrame(columns=NEWS_COLUMNS)
        df = df.reindex(columns=NEWS_COLUMNS)
        df["datetime"] = pd.to_datetime(df["datetime"], errors="coerce")
        return df.dropna(subset=["symbol", "headline"]).reset_index(drop=True)


def create_sample_news(path: Path) -> pd.DataFrame:
    """Create sample U.S. stock news data."""
    rows = [
        {
            "datetime": "2026-04-29 08:15:00",
            "symbol": "NVDA",
            "headline": "NVIDIA announces expanded AI accelerator supply agreement with major cloud customers",
            "source": "SampleWire",
            "url": "https://example.com/nvda-ai-contract",
            "category": "ai",
            "sentiment": "positive",
        },
        {
            "datetime": "2026-04-29 08:35:00",
            "symbol": "TSLA",
            "headline": "Tesla gains premarket after analyst raises delivery and margin outlook",
            "source": "SampleWire",
            "url": "https://example.com/tsla-analyst",
            "category": "analyst_rating",
            "sentiment": "positive",
        },
        {
            "datetime": "2026-04-29 09:00:00",
            "symbol": "AMD",
            "headline": "AMD chip demand improves as semiconductor orders accelerate",
            "source": "SampleWire",
            "url": "https://example.com/amd-semiconductor",
            "category": "semiconductor",
            "sentiment": "positive",
        },
        {
            "datetime": "2026-04-29 09:05:00",
            "symbol": "PLTR",
            "headline": "Palantir wins new government analytics contract",
            "source": "SampleWire",
            "url": "https://example.com/pltr-contract",
            "category": "contract",
            "sentiment": "positive",
        },
        {
            "datetime": "2026-04-29 09:20:00",
            "symbol": "COIN",
            "headline": "Crypto-linked equities rise as bitcoin momentum lifts trading activity",
            "source": "SampleWire",
            "url": "https://example.com/coin-macro",
            "category": "macro",
            "sentiment": "positive",
        },
        {
            "datetime": "2026-04-29 09:25:00",
            "symbol": "SMCI",
            "headline": "Super Micro faces accounting review questions after filing update",
            "source": "SampleWire",
            "url": "https://example.com/smci-accounting",
            "category": "investigation",
            "sentiment": "negative",
        },
        {
            "datetime": "2026-04-29 09:30:00",
            "symbol": "MSTR",
            "headline": "MicroStrategy shares jump with bitcoin exposure but volatility remains elevated",
            "source": "SampleWire",
            "url": "https://example.com/mstr-volatility",
            "category": "macro",
            "sentiment": "neutral",
        },
        {
            "datetime": "2026-04-29 09:35:00",
            "symbol": "AAPL",
            "headline": "Apple trades flat ahead of product event",
            "source": "SampleWire",
            "url": "https://example.com/aapl-event",
            "category": "macro",
            "sentiment": "neutral",
        },
    ]
    df = pd.DataFrame(rows, columns=NEWS_COLUMNS)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return df

