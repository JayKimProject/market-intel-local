"""Skill: report_gen
Render and save structured Markdown market reports."""

from __future__ import annotations

import datetime
import os
from typing import Any


def render_summary_table(rows: list[dict[str, Any]]) -> str:
    """Convert a list of dicts to a Markdown table."""
    if not rows:
        return "_No data_"
    headers = list(rows[0].keys())
    lines = ["| " + " | ".join(headers) + " |",
             "| " + " | ".join("---" for _ in headers) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(str(row.get(h, "")) for h in headers) + " |")
    return "\n".join(lines)


def _fmt(val: Any, pct: bool = False, dollar: bool = False) -> str:
    if val is None:
        return "N/A"
    if isinstance(val, float):
        if pct:
            return f"{val * 100:.2f}%"
        if dollar:
            if val >= 1e9:
                return f"${val/1e9:.2f}B"
            if val >= 1e6:
                return f"${val/1e6:.2f}M"
            return f"${val:,.2f}"
        return f"{val:.2f}"
    return str(val)


def render_report(
    symbol: str,
    quote: dict[str, Any],
    technicals: dict[str, Any],
    news_result: dict[str, Any],
    financials: dict[str, Any] | None = None,
) -> str:
    """Render a full Markdown market report."""
    today = datetime.date.today().isoformat()
    signal = technicals.get("signal", "HOLD")
    confidence = technicals.get("confidence", 0.0)
    sentiment = news_result.get("sentiment", 0.0)
    sentiment_label = "Bullish" if sentiment > 0.2 else "Bearish" if sentiment < -0.2 else "Neutral"
    signal_emoji = {"BUY": "🟢", "SELL": "🔴", "HOLD": "🟡"}.get(signal, "⚪")

    lines = [
        f"# Market Report: {symbol.upper()} — {today}",
        "",
        f"> **Signal:** {signal_emoji} **{signal}** (confidence: {confidence:.0%})  "
        f"| **Sentiment:** {sentiment_label} ({sentiment:+.2f})",
        "",
        "---",
        "",
        "## Price Summary",
        "",
        render_summary_table([{
            "Metric": k, "Value": v
        } for k, v in {
            "Price": _fmt(quote.get("price"), dollar=True),
            "Change": f"{_fmt(quote.get('change'), dollar=True)} ({_fmt(quote.get('change_pct'))}%)",
            "Volume": f"{quote.get('volume', 0):,}",
            "Market Cap": _fmt(quote.get("market_cap"), dollar=True),
            "52W High": _fmt(quote.get("week_52_high"), dollar=True),
            "52W Low": _fmt(quote.get("week_52_low"), dollar=True),
        }.items()]),
        "",
        "## Technical Analysis",
        "",
    ]

    for reason in technicals.get("reasons", []):
        lines.append(f"- {reason}")
    lines.append("")

    if financials:
        lines += [
            "## Financials",
            "",
            render_summary_table([{
                "Metric": k, "Value": v
            } for k, v in {
                "P/E Ratio": _fmt(financials.get("pe_ratio")),
                "Forward P/E": _fmt(financials.get("forward_pe")),
                "EPS": _fmt(financials.get("eps"), dollar=True),
                "Gross Margin": _fmt(financials.get("gross_margin"), pct=True),
                "Net Margin": _fmt(financials.get("net_margin"), pct=True),
                "ROE": _fmt(financials.get("roe"), pct=True),
                "Debt/Equity": _fmt(financials.get("debt_to_equity")),
                "Beta": _fmt(financials.get("beta")),
            }.items()]),
            "",
        ]

    lines += [
        "## News & Sentiment",
        "",
        f"**Overall sentiment:** {sentiment_label} ({sentiment:+.2f})",
        "",
        "**Summary:**",
        news_result.get("summary", "_No summary available._"),
        "",
    ]

    risks = news_result.get("key_risks", [])
    catalysts = news_result.get("catalysts", [])
    if risks:
        lines.append("**Key risks:**")
        lines += [f"- {r}" for r in risks]
        lines.append("")
    if catalysts:
        lines.append("**Catalysts:**")
        lines += [f"- {c}" for c in catalysts]
        lines.append("")

    return "\n".join(lines)


def save_report(content: str, symbol: str, out_dir: str = "output/reports") -> str:
    """Write the report to disk and return the file path."""
    os.makedirs(out_dir, exist_ok=True)
    today = datetime.date.today().strftime("%Y%m%d")
    path = os.path.join(out_dir, f"{symbol.upper()}_{today}.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)
    return path


SKILL_META = {
    "name": "report_gen",
    "version": "1.0.0",
    "description": "Render and save structured Markdown market reports",
    "author": "openclaw-agent",
    "tags": ["reporting", "markdown", "export"],
}
