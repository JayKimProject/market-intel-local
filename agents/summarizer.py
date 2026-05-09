"""
News Analyst Agent — local Ollama (llama3.2 by default)
Fetches headlines, scores sentiment, writes a concise summary.
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import AGENT_MODELS
from llm import chat_with_tools, extract_json
from skills.news_fetch import fetch_yahoo_news, score_sentiment, summarize_headlines

MODEL = AGENT_MODELS["summarizer"]

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "fetch_company_news",
            "description": "Fetch recent news headlines for a stock ticker symbol.",
            "parameters": {
                "type": "object",
                "properties": {
                    "symbol":    {"type": "string"},
                    "max_items": {"type": "integer", "default": 10},
                },
                "required": ["symbol"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "score_sentiment",
            "description": "Score text for market sentiment. Returns a float from -1 (bearish) to +1 (bullish).",
            "parameters": {
                "type": "object",
                "properties": {"text": {"type": "string"}},
                "required": ["text"],
            },
        },
    },
]

TOOL_MAP = {
    "fetch_company_news": lambda **kw: fetch_yahoo_news(kw["symbol"], kw.get("max_items", 10)),
    "score_sentiment":    lambda **kw: {"score": score_sentiment(kw["text"])},
}

SYSTEM = """You are a financial News Analyst. For the given stock symbol:
1. Call fetch_company_news to get recent headlines.
2. Call score_sentiment on the combined headlines text.
3. Based on the headlines, identify key risks and catalysts.

Output ONLY this JSON:
{
  "symbol": "SYMBOL",
  "sentiment": 0.0,
  "summary": "2-3 sentence summary of the news",
  "key_risks": ["risk1", "risk2"],
  "catalysts": ["catalyst1", "catalyst2"]
}"""


def run(symbol: str) -> dict:
    print(f"[Summarizer/{MODEL}] {symbol}")
    articles_cache: list[dict] = []

    def _fetch(**kw):
        arts = fetch_yahoo_news(kw["symbol"], kw.get("max_items", 10))
        articles_cache.extend(arts)
        return arts

    local_map = {
        "fetch_company_news": _fetch,
        "score_sentiment": TOOL_MAP["score_sentiment"],
    }

    final_text, _ = chat_with_tools(
        model=MODEL,
        system=SYSTEM,
        user=f"Analyze recent news for {symbol}.",
        tools=TOOLS,
        tool_map=local_map,
        label=f"Summarizer:{symbol}",
        result_key="result",
    )

    # Parse model's JSON output
    parsed = extract_json(final_text)
    if isinstance(parsed, dict) and "summary" in parsed:
        return {
            "symbol": symbol,
            "sentiment": float(parsed.get("sentiment", 0.0)),
            "summary": parsed.get("summary", ""),
            "key_risks": parsed.get("key_risks", []),
            "catalysts": parsed.get("catalysts", []),
        }

    # Fallback: compute from fetched articles directly
    if not articles_cache:
        articles_cache = fetch_yahoo_news(symbol, 10)

    headlines = [a.get("title", "") for a in articles_cache if a.get("title")]
    scores = [score_sentiment(h) for h in headlines]
    avg_sent = round(sum(scores) / len(scores), 3) if scores else 0.0
    summary_bullets = summarize_headlines(headlines)

    return {
        "symbol": symbol,
        "sentiment": avg_sent,
        "summary": summary_bullets,
        "key_risks": [],
        "catalysts": [],
    }
