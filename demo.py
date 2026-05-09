"""
OpenClaw Market Intelligence (Local) — Demo
============================================
Runs the full pipeline using only local Ollama models. No API keys needed.

Usage:
  python demo.py                    # default: NVDA AAPL
  python demo.py TSLA MSFT AMD     # custom symbols
  python demo.py NVDA --serve      # run pipeline then launch dashboard
  python demo.py --fast NVDA       # skip orchestrator, run agents directly
"""
from __future__ import annotations

import os
import sys
import time

DIVIDER = "=" * 65


def check_ollama() -> None:
    """Verify Ollama is running and required models are available."""
    import subprocess
    result = subprocess.run(["ollama", "list"], capture_output=True, text=True)
    if result.returncode != 0:
        print("ERROR: Ollama is not running. Start it with: ollama serve", file=sys.stderr)
        sys.exit(1)

    from config import MODEL_PRIMARY, MODEL_FAST
    lines = result.stdout.lower()
    missing = []
    for m in set([MODEL_PRIMARY, MODEL_FAST]):
        if m.split(":")[0] not in lines:
            missing.append(m)
    if missing:
        print(f"WARNING: These models may not be pulled: {missing}")
        print(f"Run: ollama pull {' '.join(missing)}")


def run_fast(symbols: list[str]) -> None:
    """Run agents directly without the orchestrator (faster, more predictable)."""
    from agents.researcher import run as research
    from agents.analyst import run as analyze
    from agents.summarizer import run as summarize
    from agents.dashboard_agent import run as update_dash
    from skills.report_gen import render_report, save_report

    print(f"\n[Fast Mode] Symbols: {', '.join(symbols)}")
    raw = research(symbols)

    for sym in symbols:
        sym_data = raw.get(sym, {})
        history = sym_data.get("history", [])
        quote = sym_data.get("quote", {})
        financials = sym_data.get("financials", {})

        print(f"\n── {sym} ──")
        technicals = analyze(sym, history)
        news_result = summarize(sym)
        update_dash(sym, history, technicals, news_result)

        report = render_report(sym, quote, technicals, news_result, financials)
        path = save_report(report, sym)
        print(f"  Report: {path}")
        print(f"  Signal: {technicals.get('signal')} | Sentiment: {news_result.get('sentiment', 0):+.2f}")


def main() -> None:
    args = sys.argv[1:]
    serve = "--serve" in args
    fast  = "--fast"  in args
    symbols = [a.upper() for a in args if not a.startswith("--")] or ["NVDA", "AAPL"]

    print(DIVIDER)
    print("  OpenClaw Market Intelligence  [LOCAL MODE]")
    print(f"  Symbols : {', '.join(symbols)}")
    from config import AGENT_MODELS
    print(f"  Primary : {AGENT_MODELS['orchestrator']}")
    print(f"  Fast    : {AGENT_MODELS['researcher']}")
    print(f"  Mode    : {'fast (direct agents)' if fast else 'orchestrated'}")
    print(DIVIDER)

    check_ollama()
    t0 = time.time()

    if fast:
        run_fast(symbols)
    else:
        from agents.orchestrator import run as orchestrator_run
        query = (
            f"Analyze these stocks and update the dashboard: {', '.join(symbols)}. "
            "For each: research data, run technical analysis, summarize news, "
            "update dashboard, write report."
        )
        summary = orchestrator_run(query)
        print(f"\n{summary}")

    elapsed = time.time() - t0
    print(DIVIDER)
    print(f"  Done in {elapsed:.1f}s")
    print(f"  Dashboard data : dashboard/data/")
    print(f"  Reports        : output/reports/")

    if serve:
        print(f"\n  Starting dashboard at http://localhost:8080 …")
        import uvicorn
        uvicorn.run("dashboard.server:app", host="0.0.0.0", port=8080, reload=False)


if __name__ == "__main__":
    main()
