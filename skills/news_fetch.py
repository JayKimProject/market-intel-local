"""Skill: news_fetch
Fetch market news from Yahoo Finance and RSS feeds, score sentiment."""

from __future__ import annotations

import re
from typing import Any

import feedparser
import yfinance as yf

BULLISH_WORDS = {
    "surge", "soar", "rally", "beat", "strong", "gain", "rise", "record",
    "growth", "profit", "upgrade", "buy", "bullish", "outperform", "jump",
    "breakthrough", "boost", "positive", "exceed", "upside",
}
BEARISH_WORDS = {
    "fall", "drop", "decline", "miss", "weak", "loss", "cut", "downgrade",
    "sell", "bearish", "underperform", "crash", "plunge", "concern", "risk",
    "lawsuit", "investigation", "warning", "negative", "downside", "layoff",
}

MARKET_RSS_FEEDS = {
    "general": "https://feeds.finance.yahoo.com/rss/2.0/headline?s=^GSPC&region=US&lang=en-US",
    "tech": "https://feeds.finance.yahoo.com/rss/2.0/headline?s=QQQ&region=US&lang=en-US",
}


def fetch_yahoo_news(symbol: str, max_items: int = 10) -> list[dict[str, Any]]:
    """Fetch recent news articles for a ticker from Yahoo Finance."""
    ticker = yf.Ticker(symbol.upper())
    raw = getattr(ticker, "news", None) or []
    items = []
    for article in raw[:max_items]:
        items.append({
            "title": article.get("title", ""),
            "publisher": article.get("publisher", ""),
            "url": article.get("link", ""),
            "published": article.get("providerPublishTime", 0),
        })
    return items


def fetch_rss(url: str, max_items: int = 10) -> list[dict[str, Any]]:
    """Parse an RSS feed and return headline items."""
    feed = feedparser.parse(url)
    items = []
    for entry in feed.entries[:max_items]:
        items.append({
            "title": entry.get("title", ""),
            "summary": entry.get("summary", "")[:300],
            "url": entry.get("link", ""),
            "published": entry.get("published", ""),
        })
    return items


def score_sentiment(text: str) -> float:
    """Rule-based sentiment score: -1 (bearish) to +1 (bullish)."""
    words = set(re.findall(r"\b\w+\b", text.lower()))
    bull = len(words & BULLISH_WORDS)
    bear = len(words & BEARISH_WORDS)
    total = bull + bear
    if total == 0:
        return 0.0
    return round((bull - bear) / total, 3)


def summarize_headlines(headlines: list[str]) -> str:
    """Return the top-3 most sentiment-charged headlines as a bullet list."""
    scored = sorted(headlines, key=lambda h: abs(score_sentiment(h)), reverse=True)
    bullets = [f"- {h}" for h in scored[:3]]
    return "\n".join(bullets) if bullets else "- No headlines available."


SKILL_META = {
    "name": "news_fetch",
    "version": "1.0.0",
    "description": "Fetch market news from Yahoo Finance and RSS feeds, score sentiment",
    "author": "openclaw-agent",
    "tags": ["news", "sentiment", "nlp"],
}
