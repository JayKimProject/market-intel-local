"""
Orchestrator Agent — local Ollama (gemma4:31b-cloud by default)
Parses the user query, fans out to specialist agents, merges results,
writes the final Markdown report.
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import AGENT_MODELS
from llm import chat_with_tools, extract_json
from skills.market_data import search_symbol
from skills.report_gen import render_report, save_report

MODEL = AGENT_MODELS["orchestrator"]

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "run_research",
            "description": "Run the Researcher agent to fetch quotes, history, and financials.",
            "parameters": {
                "type": "object",
                "properties": {
                    "symbols": {"type": "array", "items": {"type": "string"}},
                    "period":  {"type": "string", "default": "3mo"},
                },
                "required": ["symbols"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_technical_analysis",
            "description": "Run the Technical Analyst on a symbol's price history.",
            "parameters": {
                "type": "object",
                "properties": {
                    "symbol":  {"type": "string"},
                    "history": {"type": "array", "description": "OHLCV list from researcher"},
                },
                "required": ["symbol", "history"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_news_analysis",
            "description": "Run the News Analyst to fetch and summarize news for a symbol.",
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
            "name": "run_dashboard_update",
            "description": "Update the live dashboard for a symbol.",
            "parameters": {
                "type": "object",
                "properties": {
                    "symbol":      {"type": "string"},
                    "history":     {"type": "array"},
                    "technicals":  {"type": "object"},
                    "news_result": {"type": "object"},
                },
                "required": ["symbol", "history", "technicals", "news_result"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_report",
            "description": "Save the final Markdown market report for a symbol.",
            "parameters": {
                "type": "object",
                "properties": {
                    "symbol":      {"type": "string"},
                    "quote":       {"type": "object"},
                    "technicals":  {"type": "object"},
                    "news_result": {"type": "object"},
                    "financials":  {"type": "object"},
                },
                "required": ["symbol", "quote", "technicals", "news_result"],
            },
        },
    },
]

# Lazy imports inside the dispatch so agents load only when needed
def _dispatch(name: str, inputs: dict):
    if name == "run_research":
        from agents.researcher import run as r
        return r(inputs["symbols"], inputs.get("period", "3mo"))

    elif name == "run_technical_analysis":
        from agents.analyst import run as r
        return r(inputs["symbol"], inputs.get("history", []))

    elif name == "run_news_analysis":
        from agents.summarizer import run as r
        return r(inputs["symbol"])

    elif name == "run_dashboard_update":
        from agents.dashboard_agent import run as r
        path = r(inputs["symbol"], inputs.get("history", []),
                  inputs.get("technicals", {}), inputs.get("news_result", {}))
        return {"status": "ok", "path": path}

    elif name == "write_report":
        report = render_report(
            inputs["symbol"],
            inputs.get("quote", {}),
            inputs.get("technicals", {}),
            inputs.get("news_result", {}),
            inputs.get("financials"),
        )
        path = save_report(report, inputs["symbol"])
        return {"status": "ok", "path": path, "preview": report[:400]}

    return {"error": f"Unknown tool: {name}"}


SYSTEM = """You are the OpenClaw Market Intelligence Orchestrator running on a local LLM.
Use the tools to run this exact pipeline for EVERY symbol in the query:
  1. run_research([symbols])          — fetch quotes + history + financials
  2. run_technical_analysis(symbol, history) — compute indicators and signal
  3. run_news_analysis(symbol)        — fetch and summarize news
  4. run_dashboard_update(...)        — write chart data to the dashboard
  5. write_report(...)                — save the Markdown report

Complete all 5 steps for every symbol before stopping.
After all steps: write a short plain-text summary with symbol, signal, and report path."""


def run(query: str) -> str:
    print(f"\n[Orchestrator/{MODEL}] {query}")

    tool_map = {
        "run_research":           lambda **kw: _dispatch("run_research", kw),
        "run_technical_analysis": lambda **kw: _dispatch("run_technical_analysis", kw),
        "run_news_analysis":      lambda **kw: _dispatch("run_news_analysis", kw),
        "run_dashboard_update":   lambda **kw: _dispatch("run_dashboard_update", kw),
        "write_report":           lambda **kw: _dispatch("write_report", kw),
    }

    _, _ = chat_with_tools(
        model=MODEL,
        system=SYSTEM,
        user=query,
        tools=TOOLS,
        tool_map=tool_map,
        label="Orchestrator",
        max_steps=35,
        result_key="summary",
    )
    return "Pipeline complete. Check dashboard/data/ and output/reports/."
