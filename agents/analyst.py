"""
Technical Analyst Agent — local Ollama (gemma4:31b-cloud by default)
Computes indicators from price history and generates a trading signal.
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import AGENT_MODELS
from llm import chat_with_tools, extract_json
from skills.technical_indicators import (
    sma, ema, rsi, macd, bollinger_bands, support_resistance, generate_signal,
)

MODEL = AGENT_MODELS["analyst"]

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "compute_sma",
            "description": "Compute Simple Moving Averages for specified windows.",
            "parameters": {
                "type": "object",
                "properties": {
                    "prices": {"type": "array", "items": {"type": "number"}},
                    "windows": {"type": "array", "items": {"type": "integer"}, "default": [20, 50]},
                },
                "required": ["prices"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "compute_rsi",
            "description": "Compute RSI-14 from close prices (returns list 0-100).",
            "parameters": {
                "type": "object",
                "properties": {
                    "prices": {"type": "array", "items": {"type": "number"}},
                    "period": {"type": "integer", "default": 14},
                },
                "required": ["prices"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "compute_macd",
            "description": "Compute MACD line, signal line, and histogram from close prices.",
            "parameters": {
                "type": "object",
                "properties": {
                    "prices": {"type": "array", "items": {"type": "number"}}
                },
                "required": ["prices"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "compute_bollinger_bands",
            "description": "Compute Bollinger Bands (upper/mid/lower) from close prices.",
            "parameters": {
                "type": "object",
                "properties": {
                    "prices": {"type": "array", "items": {"type": "number"}},
                    "window": {"type": "integer", "default": 20},
                },
                "required": ["prices"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "generate_signal",
            "description": "Generate BUY/HOLD/SELL signal from the latest indicator values.",
            "parameters": {
                "type": "object",
                "properties": {
                    "rsi_val":       {"type": "number", "description": "Latest RSI value"},
                    "macd_hist":     {"type": "number", "description": "Latest MACD histogram value"},
                    "price_vs_ma20": {"type": "number", "description": "Latest price minus MA20"},
                },
            },
        },
    },
]

TOOL_MAP = {
    "compute_sma": lambda **kw: {f"ma{w}": sma(kw["prices"], w)[-60:] for w in kw.get("windows", [20, 50])},
    "compute_rsi": lambda **kw: {"rsi": rsi(kw["prices"], kw.get("period", 14))[-60:]},
    "compute_macd": lambda **kw: {k: v[-60:] if isinstance(v, list) else v for k, v in macd(kw["prices"]).items()},
    "compute_bollinger_bands": lambda **kw: {
        k: v[-60:] if isinstance(v, list) else v
        for k, v in bollinger_bands(kw["prices"], kw.get("window", 20)).items()
    },
    "generate_signal": lambda **kw: generate_signal(
        kw.get("rsi_val"), kw.get("macd_hist"), kw.get("price_vs_ma20")
    ),
}

SYSTEM = """You are a Technical Analyst. Given stock price history, use the tools to:
1. compute_sma with windows [20, 50]
2. compute_rsi
3. compute_macd
4. compute_bollinger_bands
5. generate_signal using the LATEST values: rsi_val (last non-null RSI), macd_hist (last non-null histogram), price_vs_ma20 (last close - last MA20)

After all tool calls, output ONLY this JSON (no other text):
{
  "symbol": "SYMBOL",
  "signal": "BUY|HOLD|SELL",
  "confidence": 0.0,
  "reasons": ["reason1", "reason2"],
  "indicators": {"ma20": [...], "ma50": [...], "rsi": [...], "macd": [...], "histogram": [...], "bb_upper": [...], "bb_lower": [...]}
}"""


def run(symbol: str, history: list[dict]) -> dict:
    print(f"[Analyst/{MODEL}] {symbol} — {len(history)} bars")
    if not history:
        return {"symbol": symbol, "signal": "HOLD", "confidence": 0.5, "reasons": ["No data"], "indicators": {}}

    prices = [r["close"] for r in history]
    user = (
        f"Analyze {symbol}. {len(prices)} daily close prices. "
        f"Latest price: {prices[-1]:.4f}. "
        f"Prices (last 90): {json.dumps(prices[-90:])}"
    )
    indicator_data: dict = {}
    signal_data: dict = {"signal": "HOLD", "confidence": 0.5, "reasons": []}

    # Custom tool map that accumulates results
    def _sma(**kw):
        r = TOOL_MAP["compute_sma"](**kw)
        indicator_data.update(r)
        return r

    def _rsi(**kw):
        r = TOOL_MAP["compute_rsi"](**kw)
        indicator_data.update(r)
        return r

    def _macd(**kw):
        r = TOOL_MAP["compute_macd"](**kw)
        indicator_data.update(r)
        return r

    def _bb(**kw):
        r = TOOL_MAP["compute_bollinger_bands"](**kw)
        indicator_data["bb_upper"] = r.get("upper", [])
        indicator_data["bb_lower"] = r.get("lower", [])
        indicator_data["bb_mid"]   = r.get("mid", [])
        return r

    def _signal(**kw):
        r = TOOL_MAP["generate_signal"](**kw)
        signal_data.update(r)
        return r

    local_map = {
        "compute_sma": _sma,
        "compute_rsi": _rsi,
        "compute_macd": _macd,
        "compute_bollinger_bands": _bb,
        "generate_signal": _signal,
    }

    final_text, _ = chat_with_tools(
        model=MODEL,
        system=SYSTEM,
        user=user,
        tools=TOOLS,
        tool_map=local_map,
        label=f"Analyst:{symbol}",
        result_key="result",
    )

    # Try to parse the JSON output from the model
    parsed = extract_json(final_text)
    if isinstance(parsed, dict):
        signal_data.update({k: v for k, v in parsed.items() if k in ("signal", "confidence", "reasons")})
        if "indicators" in parsed:
            indicator_data.update(parsed["indicators"])

    # Fallback: compute directly if tools weren't called
    if not indicator_data:
        indicator_data = {
            **{f"ma{w}": sma(prices, w)[-60:] for w in [20, 50]},
            **{"rsi": rsi(prices)[-60:]},
            **{k: v[-60:] if isinstance(v, list) else v for k, v in macd(prices).items()},
        }
        ma20_vals = [v for v in indicator_data.get("ma20", []) if v is not None]
        rsi_vals  = [v for v in indicator_data.get("rsi", [])  if v is not None]
        hist_vals = [v for v in indicator_data.get("histogram", []) if v is not None]
        sig = generate_signal(
            rsi_vals[-1] if rsi_vals else None,
            hist_vals[-1] if hist_vals else None,
            (prices[-1] - ma20_vals[-1]) if ma20_vals else None,
        )
        signal_data.update(sig)

    return {
        "symbol": symbol,
        "signal": signal_data.get("signal", "HOLD"),
        "confidence": signal_data.get("confidence", 0.5),
        "reasons": signal_data.get("reasons", []),
        "indicators": indicator_data,
    }
