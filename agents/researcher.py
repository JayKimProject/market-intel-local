"""
Researcher Agent — local Ollama (llama3.2 by default)
Fetches raw market data: quotes, history, financials.
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import AGENT_MODELS
from llm import chat_with_tools
from skills.market_data import get_quote, get_history, get_financials, get_movers

MODEL = AGENT_MODELS["researcher"]

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_stock_quote",
            "description": "Get live stock quote: price, change %, volume, market cap.",
            "parameters": {
                "type": "object",
                "properties": {"symbol": {"type": "string", "description": "Ticker e.g. NVDA"}},
                "required": ["symbol"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_historical_data",
            "description": "Get daily OHLCV price history for a stock. period: 1mo/3mo/6mo/1y.",
            "parameters": {
                "type": "object",
                "properties": {
                    "symbol": {"type": "string"},
                    "period": {"type": "string", "default": "3mo"},
                    "interval": {"type": "string", "default": "1d"},
                },
                "required": ["symbol"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_financials",
            "description": "Get P/E, EPS, margins, ROE, beta for a stock.",
            "parameters": {
                "type": "object",
                "properties": {"symbol": {"type": "string"}},
                "required": ["symbol"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_market_movers",
            "description": "Get today's top gainers and losers from the default watchlist.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]

TOOL_MAP = {
    "get_stock_quote":    lambda **kw: get_quote(kw["symbol"]),
    "get_historical_data": lambda **kw: get_history(kw["symbol"], kw.get("period", "3mo"), kw.get("interval", "1d")),
    "get_financials":     lambda **kw: get_financials(kw["symbol"]),
    "get_market_movers":  lambda **kw: get_movers(),
}

SYSTEM = """You are a Market Researcher. Use the provided tools to fetch data for each stock symbol requested.
For each symbol call: get_stock_quote, get_historical_data (period=3mo), get_financials.
After all calls are done, output a JSON object mapping each symbol to its data:
{"SYMBOL": {"quote": {...}, "history": [...], "financials": {...}}}"""


def run(symbols: list[str], period: str = "3mo") -> dict:
    print(f"[Researcher/{MODEL}] {symbols}")
    collected: dict = {sym: {} for sym in symbols}

    for sym in symbols:
        user = f"Fetch quote, {period} history, and financials for {sym}."
        _, data = chat_with_tools(
            model=MODEL,
            system=SYSTEM,
            user=user,
            tools=TOOLS,
            tool_map=TOOL_MAP,
            label=f"Researcher:{sym}",
            result_key="data",
        )
        # Directly fetch if agent didn't call tools (small model fallback)
        try:
            collected[sym] = {
                "quote":      data.get("quote")      or get_quote(sym),
                "history":    data.get("history")    or get_history(sym, period),
                "financials": data.get("financials") or get_financials(sym),
            }
        except Exception as e:
            collected[sym] = {"error": str(e)}
        print(f"  [Researcher] {sym}: {len(collected[sym].get('history', []))} bars")

    return collected
