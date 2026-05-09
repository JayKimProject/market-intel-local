"""
MCP Server: market-data
=======================
Exposes stock market data tools via the Model Context Protocol (stdio transport).

Run standalone:
  python mcp_servers/market_data_server.py

Register in Claude Desktop (claude_desktop_config.json):
  {
    "mcpServers": {
      "market-data": {
        "command": "python",
        "args": ["/abs/path/to/mcp_servers/market_data_server.py"]
      }
    }
  }
"""

import asyncio
import json
import sys
import os

# Allow running from repo root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types

from skills.market_data import get_quote, get_history, get_financials, get_movers, search_symbol

server = Server("market-data")


@server.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="get_stock_quote",
            description="Get live stock quote: price, change %, volume, market cap, 52-week range.",
            inputSchema={
                "type": "object",
                "properties": {
                    "symbol": {"type": "string", "description": "Ticker symbol e.g. AAPL, NVDA"}
                },
                "required": ["symbol"],
            },
        ),
        types.Tool(
            name="get_historical_data",
            description="Get historical OHLCV data for a stock.",
            inputSchema={
                "type": "object",
                "properties": {
                    "symbol": {"type": "string"},
                    "period": {
                        "type": "string",
                        "enum": ["1d", "5d", "1mo", "3mo", "6mo", "1y", "2y", "5y"],
                        "default": "3mo",
                    },
                    "interval": {
                        "type": "string",
                        "enum": ["1m", "5m", "15m", "1h", "1d", "1wk"],
                        "default": "1d",
                    },
                },
                "required": ["symbol"],
            },
        ),
        types.Tool(
            name="get_financials",
            description="Get key financial ratios: P/E, EPS, margins, ROE, beta.",
            inputSchema={
                "type": "object",
                "properties": {"symbol": {"type": "string"}},
                "required": ["symbol"],
            },
        ),
        types.Tool(
            name="get_market_movers",
            description="Get today's top gainers and losers from the default watchlist.",
            inputSchema={
                "type": "object",
                "properties": {
                    "symbols": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional custom watchlist; defaults to top tech stocks",
                    }
                },
            },
        ),
        types.Tool(
            name="search_symbol",
            description="Resolve a company name to a ticker symbol.",
            inputSchema={
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    try:
        if name == "get_stock_quote":
            result = get_quote(arguments["symbol"])
        elif name == "get_historical_data":
            result = get_history(
                arguments["symbol"],
                arguments.get("period", "3mo"),
                arguments.get("interval", "1d"),
            )
        elif name == "get_financials":
            result = get_financials(arguments["symbol"])
        elif name == "get_market_movers":
            result = get_movers(arguments.get("symbols"))
        elif name == "search_symbol":
            result = search_symbol(arguments["query"])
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
