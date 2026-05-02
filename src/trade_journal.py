"""CSV-based trade journal."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .config import TRADE_JOURNAL_PATH


TRADE_JOURNAL_COLUMNS = [
    "date",
    "symbol",
    "entry_price",
    "exit_price",
    "quantity",
    "profit_loss",
    "profit_loss_pct",
    "entry_reason",
    "exit_reason",
    "emotion_note",
    "mistake_note",
    "lesson_learned",
]


@dataclass
class TradeJournal:
    """Manage trade journal records in CSV format."""

    journal_path: Path = TRADE_JOURNAL_PATH

    def load(self) -> pd.DataFrame:
        """Load journal CSV or return an empty journal."""
        if not self.journal_path.exists():
            return pd.DataFrame(columns=TRADE_JOURNAL_COLUMNS)
        df = pd.read_csv(self.journal_path)
        return df.reindex(columns=TRADE_JOURNAL_COLUMNS)

    def add_trade(self, record: dict[str, object]) -> pd.DataFrame:
        """Add a new trade record and save it."""
        journal = self.load()
        clean_record = {col: record.get(col, "") for col in TRADE_JOURNAL_COLUMNS}
        updated = pd.concat([journal, pd.DataFrame([clean_record])], ignore_index=True)
        self.save(updated)
        return updated

    def save(self, journal: pd.DataFrame) -> None:
        """Save the journal to CSV."""
        self.journal_path.parent.mkdir(parents=True, exist_ok=True)
        journal.reindex(columns=TRADE_JOURNAL_COLUMNS).to_csv(self.journal_path, index=False)

    def query_by_symbol(self, symbol: str) -> pd.DataFrame:
        """Return journal records for a symbol."""
        journal = self.load()
        return journal[journal["symbol"].str.upper() == symbol.upper()].reset_index(drop=True)

    def query_by_date(self, date: str) -> pd.DataFrame:
        """Return journal records for a date string."""
        journal = self.load()
        return journal[journal["date"].astype(str).str.startswith(date)].reset_index(drop=True)

    def summarize_mistakes(self) -> pd.DataFrame:
        """Summarize repeated mistake notes for review."""
        journal = self.load()
        if journal.empty or "mistake_note" not in journal.columns:
            return pd.DataFrame(columns=["mistake_note", "count"])
        mistakes = journal["mistake_note"].dropna()
        mistakes = mistakes[mistakes.astype(str).str.strip() != ""]
        if mistakes.empty:
            return pd.DataFrame(columns=["mistake_note", "count"])
        return mistakes.value_counts().rename_axis("mistake_note").reset_index(name="count")

