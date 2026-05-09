"""
MCP Server: news
================
Exposes market news and sentiment tools via stdio MCP transport.

Run standalone:
  python mcp_servers/news_server.py
"""

import asyncio
import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types

from skills.news_fetch import (
    fetch_yahoo_news, fetch_rss, score_sentiment,
    summarize_headlines, MARKET_RSS_FEEDS,
)

server = Server("news")


@server.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="get_company_news",
            description="Fetch recent news articles for a stock ticker from Yahoo Finance.",
            inputSchema={
                "type": "object",
                "properties": {
                    "symbol": {"type": "string"},
                    "max_items": {"type": "integer", "default": 10},
                },
                "required": ["symbol"],
            },
        ),
        types.Tool(
            name="get_market_news",
            description="Fetch broad market or sector news from RSS feeds.",
            inputSchema={
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "enum": ["general", "tech"],
                        "default": "general",
                    },
                    "max_items": {"type": "integer", "default": 10},
                },
            },
        ),
        types.Tool(
            name="get_sentiment_score",
            description="Score a text string for market sentiment: -1 (bearish) to +1 (bullish).",
            inputSchema={
                "type": "object",
                "properties": {"text": {"type": "string"}},
                "required": ["text"],
            },
        ),
        types.Tool(
            name="summarize_news",
            description="Given a list of headlines, return the 3 most sentiment-charged as bullet points.",
            inputSchema={
                "type": "object",
                "properties": {
                    "headlines": {"type": "array", "items": {"type": "string"}}
                },
                "required": ["headlines"],
            },
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    try:
        if name == "get_company_news":
            articles = fetch_yahoo_news(arguments["symbol"], arguments.get("max_items", 10))
            # Attach sentiment score to each
            for a in articles:
                a["sentiment"] = score_sentiment(a.get("title", ""))
            result = {
                "symbol": arguments["symbol"].upper(),
                "articles": articles,
                "avg_sentiment": round(
                    sum(a["sentiment"] for a in articles) / len(articles), 3
                ) if articles else 0.0,
            }
        elif name == "get_market_news":
            cat = arguments.get("category", "general")
            url = MARKET_RSS_FEEDS.get(cat, MARKET_RSS_FEEDS["general"])
            articles = fetch_rss(url, arguments.get("max_items", 10))
            for a in articles:
                a["sentiment"] = score_sentiment(a.get("title", "") + " " + a.get("summary", ""))
            result = {"category": cat, "articles": articles}
        elif name == "get_sentiment_score":
            result = {"score": score_sentiment(arguments["text"])}
        elif name == "summarize_news":
            result = {"summary": summarize_headlines(arguments["headlines"])}
        else:
            result = {"error": f"Unknown tool: {name}"}
    except Exception as exc:
        result = {"error": str(exc)}

    return [types.TextContent(type="text", text=json.dumps(result, indent=2, default=str))]


async def main() -> None:
    async with stdio_server() as streams:
        await server.run(*streams, server.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
