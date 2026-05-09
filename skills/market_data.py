"""Skill: market_data
Fetch live and historical stock market data via yfinance."""

from __future__ import annotations

import json
from typing import Any

import yfinance as yf

SYMBOL_MAP: dict[str, str] = {
    "apple": "AAPL", "nvidia": "NVDA", "microsoft": "MSFT",
    "google": "GOOGL", "alphabet": "GOOGL", "amazon": "AMZN",
    "meta": "META", "facebook": "META", "tesla": "TSLA",
    "amd": "AMD", "netflix": "NFLX", "uber": "UBER",
    "intel": "INTC", "paypal": "PYPL", "shopify": "SHOP",
    "coinbase": "COIN", "palantir": "PLTR", "snowflake": "SNOW",
}

WATCHLIST = ["AAPL", "NVDA", "MSFT", "GOOGL", "META", "AMZN", "TSLA", "AMD", "NFLX", "COIN"]


def get_quote(symbol: str) -> dict[str, Any]:
    """Return current quote: price, change %, volume, market cap, 52-week range."""
    ticker = yf.Ticker(symbol.upper())
    info = ticker.info
    return {
        "symbol": symbol.upper(),
        "price": info.get("currentPrice") or info.get("regularMarketPrice"),
        "prev_close": info.get("previousClose"),
        "change": info.get("regularMarketChange"),
        "change_pct": info.get("regularMarketChangePercent"),
        "volume": info.get("regularMarketVolume"),
        "avg_volume": info.get("averageVolume"),
        "market_cap": info.get("marketCap"),
        "week_52_high": info.get("fiftyTwoWeekHigh"),
        "week_52_low": info.get("fiftyTwoWeekLow"),
        "name": info.get("longName") or info.get("shortName"),
        "sector": info.get("sector"),
        "industry": info.get("industry"),
    }


def get_history(symbol: str, period: str = "3mo", interval: str = "1d") -> list[dict[str, Any]]:
    """Return OHLCV records for the given period and interval."""
    ticker = yf.Ticker(symbol.upper())
    hist = ticker.history(period=period, interval=interval)
    records = []
    for date, row in hist.iterrows():
        records.append({
            "date": str(date.date()) if hasattr(date, "date") else str(date)[:10],
            "open": round(float(row["Open"]), 4),
            "high": round(float(row["High"]), 4),
            "low": round(float(row["Low"]), 4),
            "close": round(float(row["Close"]), 4),
            "volume": int(row["Volume"]),
        })
    return records


def get_financials(symbol: str) -> dict[str, Any]:
    """Return key financial ratios and metrics."""
    ticker = yf.Ticker(symbol.upper())
    info = ticker.info
    return {
        "symbol": symbol.upper(),
        "pe_ratio": info.get("trailingPE"),
        "forward_pe": info.get("forwardPE"),
        "peg_ratio": info.get("pegRatio"),
        "eps": info.get("trailingEps"),
        "eps_forward": info.get("forwardEps"),
        "revenue": info.get("totalRevenue"),
        "gross_margin": info.get("grossMargins"),
        "operating_margin": info.get("operatingMargins"),
        "net_margin": info.get("profitMargins"),
        "roe": info.get("returnOnEquity"),
        "roa": info.get("returnOnAssets"),
        "debt_to_equity": info.get("debtToEquity"),
        "current_ratio": info.get("currentRatio"),
        "dividend_yield": info.get("dividendYield"),
        "beta": info.get("beta"),
    }


def get_movers(symbols: list[str] | None = None) -> dict[str, list[dict]]:
    """Return top gainers and losers from the watchlist."""
    watch = symbols or WATCHLIST
    results = []
    for sym in watch:
        try:
            q = get_quote(sym)
            results.append({"symbol": sym, "price": q["price"], "change_pct": q["change_pct"] or 0.0})
        except Exception:
            pass
    results.sort(key=lambda x: x["change_pct"], reverse=True)
    return {"gainers": results[:5], "losers": results[-5:][::-1]}


def search_symbol(query: str) -> str | None:
    """Resolve a company name to a ticker symbol."""
    return SYMBOL_MAP.get(query.lower().strip())


SKILL_META = {
    "name": "market_data",
    "version": "1.0.0",
    "description": "Fetch live and historical stock market data via yfinance",
    "author": "openclaw-agent",
    "tags": ["data", "finance", "yfinance"],
}
