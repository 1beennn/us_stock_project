"""Rule-based news classification and aggregation."""

from __future__ import annotations

import pandas as pd

from .config import NEWS_POSITIVE_CATEGORIES, NEWS_RISK_CATEGORIES


KEYWORD_CATEGORY_MAP = {
    "earnings": "earnings",
    "revenue": "earnings",
    "contract": "contract",
    "deal": "contract",
    "fda": "fda",
    "ai": "ai",
    "semiconductor": "semiconductor",
    "chip": "semiconductor",
    "sec": "sec_filing",
    "filing": "sec_filing",
    "upgrade": "analyst_rating",
    "raises": "analyst_rating",
    "offering": "dilution",
    "dilution": "dilution",
    "investigation": "investigation",
    "accounting": "accounting_issue",
    "delisting": "delisting",
    "bankruptcy": "bankruptcy",
}


def classify_news(news: pd.DataFrame) -> pd.DataFrame:
    """Classify sample news into material and risk flags."""
    if news.empty:
        return news.copy()

    df = news.copy()
    df["headline"] = df["headline"].fillna("")
    df["category"] = df["category"].fillna("macro").str.lower()
    df["sentiment"] = df["sentiment"].fillna("neutral").str.lower()

    inferred_categories = []
    for _, row in df.iterrows():
        headline = row["headline"].lower()
        inferred = row["category"]
        for keyword, category in KEYWORD_CATEGORY_MAP.items():
            if keyword in headline:
                inferred = category
                break
        inferred_categories.append(inferred)

    df["classified_category"] = inferred_categories
    df["is_positive_news"] = (
        df["sentiment"].eq("positive") | df["classified_category"].isin(NEWS_POSITIVE_CATEGORIES)
    )
    df["is_negative_news"] = df["sentiment"].eq("negative")
    df["is_risk_news"] = df["classified_category"].isin(NEWS_RISK_CATEGORIES) | (
        df["is_negative_news"] & df["classified_category"].isin({"sec_filing", "investigation"})
    )
    df["news_material_score"] = df.apply(_news_material_score, axis=1)
    return df


def aggregate_news_features(classified_news: pd.DataFrame) -> pd.DataFrame:
    """Aggregate classified news by symbol for scoring and risk checks."""
    columns = [
        "symbol",
        "positive_news_count",
        "negative_news_count",
        "risk_news_count",
        "news_material_score",
        "main_news_headline",
        "risk_news_headline",
    ]
    if classified_news.empty:
        return pd.DataFrame(columns=columns)

    rows = []
    for symbol, group in classified_news.groupby("symbol"):
        group = group.sort_values("datetime")
        risk_group = group[group["is_risk_news"]]
        positive_group = group[group["is_positive_news"]]
        rows.append(
            {
                "symbol": symbol,
                "positive_news_count": int(group["is_positive_news"].sum()),
                "negative_news_count": int(group["is_negative_news"].sum()),
                "risk_news_count": int(group["is_risk_news"].sum()),
                "news_material_score": float(group["news_material_score"].clip(lower=0).sum()),
                "main_news_headline": (
                    positive_group["headline"].iloc[-1]
                    if not positive_group.empty
                    else group["headline"].iloc[-1]
                ),
                "risk_news_headline": risk_group["headline"].iloc[-1] if not risk_group.empty else "",
            }
        )
    return pd.DataFrame(rows, columns=columns)


def _news_material_score(row: pd.Series) -> float:
    """Score one news item based on category and sentiment."""
    category = str(row.get("classified_category", "macro"))
    sentiment = str(row.get("sentiment", "neutral"))
    if category in NEWS_RISK_CATEGORIES or sentiment == "negative":
        return -6.0
    if category in {"earnings", "contract", "fda"}:
        return 5.0
    if category in {"ai", "semiconductor", "analyst_rating"}:
        return 4.0
    if sentiment == "positive":
        return 2.0
    return 0.5

