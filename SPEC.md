# OpenClaw Market Intelligence (Local) — System Specification

## Overview

Fully local, zero-API-key market intelligence system.  
All inference runs through **Ollama** on the local machine.

## Models

| Role | Default Model | Notes |
|------|--------------|-------|
| Orchestrator | `gemma4:31b-cloud` | Best reasoning; coordinates all agents |
| Technical Analyst | `gemma4:31b-cloud` | Math reasoning for indicators |
| Researcher | `llama3.2:latest` | Data fetch tasks |
| News Analyst | `llama3.2:latest` | Text summarisation |
| Dashboard Agent | `llama3.2:latest` | JSON writing |

Override any model via environment variables (see `.env.example`).

## Architecture

```
User Query
    │
    ▼
┌─────────────────────────────────────────────────────────┐
│            Orchestrator (gemma4:31b-cloud)               │
│  Decomposes → dispatches → merges → writes report        │
└──────┬──────────┬──────────────┬───────────────────────┘
       │          │              │               │
       ▼          ▼              ▼               ▼
  Researcher   Technical      News          Dashboard
 (llama3.2)   Analyst       Analyst        Agent
              (gemma4)     (llama3.2)     (llama3.2)
       │          │              │               │
       └──────────┴──────────────┴───────────────┘
                          │
              ┌───────────┴───────────┐
              │   Shared llm.py       │
              │  Ollama tool loop     │
              └───────────┬───────────┘
                          │
              ┌───────────┴───────────┐
              │   MCP Servers (stdio) │
              │  market-data          │  ← yfinance
              │  news                 │  ← RSS + Yahoo
              │  dashboard            │  ← JSON files
              └───────────────────────┘
                          │
              ┌───────────┴───────────┐
              │   Live Dashboard      │
              │  FastAPI + Chart.js   │
              └───────────────────────┘
```

## Tool-Calling Fallback Strategy

Local models may not always emit tool calls reliably.  
Each agent implements a two-layer approach:

1. **Tool loop**: `llm.py:chat_with_tools()` runs up to 25 steps, accumulating tool results.
2. **Direct fallback**: if no tool calls were made, skills are called directly in Python.
3. **JSON extraction**: `llm.py:extract_json()` parses model text output when it returns JSON without tool calls.

## Data Flow

```
1. User: "Analyze NVDA and AAPL, update dashboard"
2. Orchestrator → run_research(["NVDA","AAPL"])
3. Researcher → yfinance → quote + 3mo history + financials
4. Orchestrator → run_technical_analysis(sym, history)
5. Analyst → SMA/RSI/MACD/BB → BUY/HOLD/SELL signal
6. Orchestrator → run_news_analysis(sym)
7. Summarizer → Yahoo news → sentiment + summary
8. Orchestrator → run_dashboard_update(...)
9. Dashboard Agent → dashboard/data/SYMBOL.json (atomic write)
10. Orchestrator → write_report(...)
11. Dashboard auto-refreshes at http://localhost:8080
```

## Fast Mode

`python demo.py NVDA --fast` skips the Orchestrator and runs agents directly.
Recommended when using smaller/less capable local models.

## MCP Servers

Identical to the API version — the MCP servers use yfinance and feedparser,
not LLM APIs. They can be registered in Claude Desktop or any MCP-compatible host.
