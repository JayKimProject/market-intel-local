"""
Dashboard Agent — local Ollama (llama3.2 by default)
Writes chart JSON and adds signal annotations to the dashboard.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import AGENT_MODELS
from llm import chat_with_tools
from skills.chart_utils import merge_dashboard_payload

MODEL = AGENT_MODELS["dashboard"]
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dashboard", "data")
os.makedirs(DATA_DIR, exist_ok=True)


def _write(symbol: str, payload: dict) -> dict:
    path = os.path.join(DATA_DIR, f"{symbol.upper()}.json")
    with tempfile.NamedTemporaryFile("w", dir=DATA_DIR, delete=False, suffix=".tmp") as fh:
        json.dump(payload, fh, indent=2, default=str)
        tmp = fh.name
    os.replace(tmp, path)
    return {"status": "ok", "path": path}


def _annotate(symbol: str, date: str, label: str, color: str = "#f59e0b") -> dict:
    path = os.path.join(DATA_DIR, f"{symbol.upper()}.json")
    if not os.path.exists(path):
        return {"error": f"No data for {symbol}"}
    with open(path) as fh:
        data = json.load(fh)
    data.setdefault("annotations", []).append({"date": date, "label": label, "color": color})
    _write(symbol, data)
    return {"status": "ok"}


def _read(symbol: str) -> dict:
    path = os.path.join(DATA_DIR, f"{symbol.upper()}.json")
    if not os.path.exists(path):
        return {"exists": False}
    with open(path) as fh:
        d = json.load(fh)
    return {"exists": True, "updated_at": d.get("updated_at"), "signal": d.get("signal")}


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "write_chart_data",
            "description": "Write the full dashboard JSON payload for a symbol.",
            "parameters": {
                "type": "object",
                "properties": {
                    "symbol":  {"type": "string"},
                    "payload": {"type": "object"},
                },
                "required": ["symbol", "payload"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_annotation",
            "description": "Add an event annotation marker to the chart.",
            "parameters": {
                "type": "object",
                "properties": {
                    "symbol": {"type": "string"},
                    "date":   {"type": "string", "description": "ISO date e.g. 2026-05-09"},
                    "label":  {"type": "string"},
                    "color":  {"type": "string", "default": "#f59e0b"},
                },
                "required": ["symbol", "date", "label"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_dashboard_state",
            "description": "Check whether a symbol's dashboard data already exists.",
            "parameters": {
                "type": "object",
                "properties": {"symbol": {"type": "string"}},
                "required": ["symbol"],
            },
        },
    },
]

TOOL_MAP = {
    "write_chart_data":     lambda **kw: _write(kw["symbol"], kw["payload"]),
    "add_annotation":       lambda **kw: _annotate(kw["symbol"], kw["date"], kw["label"], kw.get("color", "#f59e0b")),
    "read_dashboard_state": lambda **kw: _read(kw["symbol"]),
}

SYSTEM = """You are a Dashboard Agent. Your job:
1. Call read_dashboard_state to check if data exists.
2. Call write_chart_data with the provided payload.
3. If the signal is BUY or SELL, call add_annotation with today's date and the signal as label.
Respond with a short confirmation after completing all steps."""


def run(symbol: str, history: list[dict], technicals: dict, news_result: dict) -> str:
    import datetime
    print(f"[Dashboard/{MODEL}] {symbol} → signal={technicals.get('signal', '?')}")
    payload = merge_dashboard_payload(symbol, history, technicals, news_result)
    today = datetime.date.today().isoformat()
    signal = technicals.get("signal", "HOLD")
    user = (
        f"Update dashboard for {symbol}. Signal: {signal} "
        f"(confidence {technicals.get('confidence', 0):.0%}). Today: {today}. "
        f"Payload summary: price_series={len(history)} bars, "
        f"updated_at={payload.get('updated_at', '')}."
    )

    # Pass a stripped payload to the model (it calls write_chart_data with the real one)
    def _write_patched(**kw):
        # Always use the real payload we built, not what the model constructs
        return _write(kw.get("symbol", symbol), payload)

    local_map = {**TOOL_MAP, "write_chart_data": _write_patched}

    chat_with_tools(
        model=MODEL,
        system=SYSTEM,
        user=user,
        tools=TOOLS,
        tool_map=local_map,
        label=f"Dashboard:{symbol}",
        max_steps=8,
    )

    # Guarantee the write happened regardless of whether the model called the tool
    path = os.path.join(DATA_DIR, f"{symbol.upper()}.json")
    if not os.path.exists(path):
        _write(symbol, payload)
    if signal in ("BUY", "SELL"):
        _annotate(symbol, today, signal, "#10b981" if signal == "BUY" else "#ef4444")

    print(f"  [Dashboard] Written → {path}")
    return path
