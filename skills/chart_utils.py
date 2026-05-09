"""Skill: chart_utils
Build Chart.js-compatible dataset payloads for the dashboard."""

from __future__ import annotations

from typing import Any


def build_price_dataset(history: list[dict]) -> dict[str, Any]:
    """Return a Chart.js line dataset for closing prices."""
    return {
        "label": "Price",
        "data": [r["close"] for r in history],
        "borderColor": "#6366f1",
        "backgroundColor": "rgba(99,102,241,0.08)",
        "borderWidth": 2,
        "pointRadius": 0,
        "tension": 0.3,
        "yAxisID": "y",
    }


def build_volume_dataset(history: list[dict]) -> dict[str, Any]:
    """Return a Chart.js bar dataset for volume."""
    return {
        "label": "Volume",
        "data": [r["volume"] for r in history],
        "type": "bar",
        "backgroundColor": "rgba(148,163,184,0.3)",
        "borderWidth": 0,
        "yAxisID": "y2",
    }


def build_indicator_datasets(
    dates: list[str], indicators: dict[str, list]
) -> list[dict[str, Any]]:
    """Build overlay datasets for MA, Bollinger Bands, etc."""
    COLORS = {
        "ma20": "#f59e0b",
        "ma50": "#10b981",
        "ma200": "#ef4444",
        "bb_upper": "#94a3b8",
        "bb_lower": "#94a3b8",
        "bb_mid": "#cbd5e1",
    }
    datasets = []
    for key, values in indicators.items():
        if not values or key in ("rsi", "macd", "signal", "histogram"):
            continue
        datasets.append({
            "label": key.upper().replace("_", " "),
            "data": values,
            "borderColor": COLORS.get(key, "#64748b"),
            "backgroundColor": "transparent",
            "borderWidth": 1.5,
            "pointRadius": 0,
            "tension": 0.3,
            "borderDash": [4, 4] if "bb" in key else [],
            "yAxisID": "y",
        })
    return datasets


def make_annotation(date: str, label: str, color: str = "#f59e0b") -> dict[str, Any]:
    """Return a Chart.js annotation object for a vertical event line."""
    return {
        "type": "line",
        "xMin": date,
        "xMax": date,
        "borderColor": color,
        "borderWidth": 1,
        "borderDash": [4, 4],
        "label": {
            "content": label,
            "display": True,
            "position": "start",
            "font": {"size": 10},
            "color": color,
        },
    }


def merge_dashboard_payload(
    symbol: str,
    history: list[dict],
    indicators: dict[str, Any],
    news_result: dict[str, Any],
) -> dict[str, Any]:
    """Assemble the full JSON payload written to dashboard/data/SYMBOL.json."""
    import datetime
    dates = [r["date"] for r in history]
    price_ds = build_price_dataset(history)
    volume_ds = build_volume_dataset(history)
    indicator_ds = build_indicator_datasets(dates, indicators.get("indicators", {}))
    return {
        "symbol": symbol.upper(),
        "updated_at": datetime.datetime.utcnow().isoformat() + "Z",
        "labels": dates,
        "datasets": {
            "price": price_ds,
            "volume": volume_ds,
            "indicators": indicator_ds,
        },
        "current_price": history[-1]["close"] if history else None,
        "signal": indicators.get("signal", "HOLD"),
        "confidence": indicators.get("confidence", 0.5),
        "sentiment": news_result.get("sentiment", 0.0),
        "news_summary": news_result.get("summary", ""),
        "key_risks": news_result.get("key_risks", []),
        "catalysts": news_result.get("catalysts", []),
        "annotations": [],
    }


SKILL_META = {
    "name": "chart_utils",
    "version": "1.0.0",
    "description": "Build Chart.js-compatible dataset payloads for the live dashboard",
    "author": "openclaw-agent",
    "tags": ["visualization", "dashboard", "chartjs"],
}
