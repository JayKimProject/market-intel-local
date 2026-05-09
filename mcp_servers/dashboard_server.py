"""
MCP Server: dashboard
=====================
Manages chart data JSON files consumed by the live HTML dashboard.

Run standalone:
  python mcp_servers/dashboard_server.py
"""

import asyncio
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dashboard", "data")
os.makedirs(DATA_DIR, exist_ok=True)

server = Server("dashboard")


def _data_path(symbol: str) -> str:
    return os.path.join(DATA_DIR, f"{symbol.upper()}.json")


def _atomic_write(path: str, data: dict) -> None:
    """Write JSON atomically via a temp file + rename."""
    dir_ = os.path.dirname(path)
    with tempfile.NamedTemporaryFile("w", dir=dir_, delete=False, suffix=".tmp") as fh:
        json.dump(data, fh, indent=2, default=str)
        tmp = fh.name
    os.replace(tmp, path)


@server.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="update_chart",
            description="Write full dashboard payload (price series + indicators) for a symbol.",
            inputSchema={
                "type": "object",
                "properties": {
                    "symbol": {"type": "string"},
                    "payload": {
                        "type": "object",
                        "description": "Full chart payload from chart_utils.merge_dashboard_payload()",
                    },
                },
                "required": ["symbol", "payload"],
            },
        ),
        types.Tool(
            name="add_annotation",
            description="Add an event annotation to an existing symbol chart.",
            inputSchema={
                "type": "object",
                "properties": {
                    "symbol": {"type": "string"},
                    "date": {"type": "string", "description": "ISO date e.g. 2026-05-09"},
                    "label": {"type": "string"},
                    "color": {"type": "string", "default": "#f59e0b"},
                },
                "required": ["symbol", "date", "label"],
            },
        ),
        types.Tool(
            name="get_dashboard_state",
            description="Read current dashboard data for a symbol.",
            inputSchema={
                "type": "object",
                "properties": {"symbol": {"type": "string"}},
                "required": ["symbol"],
            },
        ),
        types.Tool(
            name="export_report",
            description="Save a Markdown report to output/reports/.",
            inputSchema={
                "type": "object",
                "properties": {
                    "symbol": {"type": "string"},
                    "content": {"type": "string", "description": "Markdown content"},
                },
                "required": ["symbol", "content"],
            },
        ),
        types.Tool(
            name="list_symbols",
            description="List all symbols currently tracked in the dashboard.",
            inputSchema={"type": "object", "properties": {}},
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    try:
        if name == "update_chart":
            sym = arguments["symbol"].upper()
            path = _data_path(sym)
            _atomic_write(path, arguments["payload"])
            result = {"status": "ok", "path": path, "symbol": sym}

        elif name == "add_annotation":
            sym = arguments["symbol"].upper()
            path = _data_path(sym)
            if not os.path.exists(path):
                result = {"error": f"No data for {sym}. Run update_chart first."}
            else:
                with open(path) as fh:
                    data = json.load(fh)
                annotation = {
                    "date": arguments["date"],
                    "label": arguments["label"],
                    "color": arguments.get("color", "#f59e0b"),
                }
                data.setdefault("annotations", []).append(annotation)
                _atomic_write(path, data)
                result = {"status": "ok", "annotation": annotation}

        elif name == "get_dashboard_state":
            sym = arguments["symbol"].upper()
            path = _data_path(sym)
            if not os.path.exists(path):
                result = {"error": f"No data for {sym}"}
            else:
                with open(path) as fh:
                    result = json.load(fh)

        elif name == "export_report":
            import datetime
            out_dir = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                "output", "reports"
            )
            os.makedirs(out_dir, exist_ok=True)
            today = datetime.date.today().strftime("%Y%m%d")
            path = os.path.join(out_dir, f"{arguments['symbol'].upper()}_{today}.md")
            with open(path, "w") as fh:
                fh.write(arguments["content"])
            result = {"status": "ok", "path": path}

        elif name == "list_symbols":
            files = [f.replace(".json", "") for f in os.listdir(DATA_DIR) if f.endswith(".json")]
            result = {"symbols": sorted(files)}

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
