"""Future market data API interfaces.

초기 MVP는 외부 API를 호출하지 않는다. 아래 클래스들은 Polygon, Finnhub,
Alpha Vantage, Yahoo Finance, SEC EDGAR, Nasdaq API로 확장할 때 연결 지점만
남겨두기 위한 인터페이스다.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

import pandas as pd


class MarketDataInterface(ABC):
    """Abstract interface for future market data providers."""

    @abstractmethod
    def fetch_price_history(self, symbols: list[str], start: str, end: str) -> pd.DataFrame:
        """Fetch OHLCV price data for symbols."""
        raise NotImplementedError

    @abstractmethod
    def fetch_realtime_quote(self, symbols: list[str]) -> pd.DataFrame:
        """Fetch realtime or delayed quotes."""
        raise NotImplementedError


class NotConnectedMarketDataProvider(MarketDataInterface):
    """Placeholder provider that intentionally performs no network calls."""

    provider_name = "not_connected"

    def fetch_price_history(self, symbols: list[str], start: str, end: str) -> pd.DataFrame:
        """Return an empty DataFrame until a real provider is configured."""
        return pd.DataFrame()

    def fetch_realtime_quote(self, symbols: list[str]) -> pd.DataFrame:
        """Return an empty DataFrame until a real provider is configured."""
        return pd.DataFrame()


class PolygonMarketDataProvider(NotConnectedMarketDataProvider):
    """Placeholder for Polygon.io integration."""

    provider_name = "polygon"


class FinnhubMarketDataProvider(NotConnectedMarketDataProvider):
    """Placeholder for Finnhub integration."""

    provider_name = "finnhub"


class AlphaVantageMarketDataProvider(NotConnectedMarketDataProvider):
    """Placeholder for Alpha Vantage integration."""

    provider_name = "alpha_vantage"


class YahooFinanceMarketDataProvider(NotConnectedMarketDataProvider):
    """Placeholder for Yahoo Finance integration."""

    provider_name = "yahoo_finance"


class SecEdgarDataProvider(NotConnectedMarketDataProvider):
    """Placeholder for SEC EDGAR filings integration."""

    provider_name = "sec_edgar"


class NasdaqMarketDataProvider(NotConnectedMarketDataProvider):
    """Placeholder for Nasdaq or other market data APIs."""

    provider_name = "nasdaq"

