# OpenClaw Market Intelligence — Local Edition

Multi-agent stock market analysis powered entirely by **local Ollama models**.
No API keys. No cloud. Runs on your machine.

**Models used:**
- `gemma4:31b-cloud` — Orchestrator + Technical Analyst (strong reasoning)
- `llama3.2:latest` — Researcher, News Analyst, Dashboard Agent (fast tasks)

## Quick Start

```bash
# 1. Install Ollama: https://ollama.com

# 2. Run setup (pulls models + installs deps)
bash setup.sh

# 3. Analyze stocks and open the dashboard
python demo.py NVDA AAPL --serve
# → open http://localhost:8080
```

## Usage

```bash
# Default symbols (NVDA, AAPL)
python demo.py

# Custom symbols
python demo.py TSLA MSFT AMD BTC-USD

# Skip orchestrator — run agents directly (more reliable with small models)
python demo.py NVDA --fast

# Run pipeline then launch dashboard
python demo.py NVDA AAPL --serve
```

## Architecture

```
Orchestrator (gemma4:31b-cloud)
  ├── Researcher   (llama3.2)  — yfinance: prices, history, financials
  ├── Analyst      (gemma4)    — RSI, MACD, Bollinger → BUY/HOLD/SELL
  ├── Summarizer   (llama3.2)  — Yahoo news, sentiment scoring
  └── Dashboard    (llama3.2)  — writes Chart.js JSON, annotations
```

All agents share a single `llm.py` Ollama tool-calling loop with automatic
fallback: if a model doesn't emit tool calls, skills are invoked directly.

## Change Models

```bash
# Use a different primary model
MODEL_PRIMARY=qwen2.5:14b python demo.py NVDA

# Override per-agent
MODEL_ANALYST=mistral:7b python demo.py NVDA --fast
```

Or set permanently in `.env`:
```
MODEL_PRIMARY=qwen2.5:14b
MODEL_FAST=llama3.2:latest
```

## Recommended Ollama Models

| Model | Size | Good for |
|-------|------|----------|
| `gemma4:31b-cloud` | 31B | Reasoning, orchestration (default primary) |
| `llama3.2:latest` | 3B | Fast tasks (default fast) |
| `qwen2.5:14b` | 14B | Strong math + coding |
| `mistral-nemo` | 12B | Good tool calling |
| `phi4:14b` | 14B | Compact + capable |

Pull any model: `ollama pull <model>`

## MCP Servers (Claude Desktop Integration)

```json
{
  "mcpServers": {
    "market-data": {
      "command": "python",
      "args": ["/abs/path/to/market-intel-local/mcp_servers/market_data_server.py"]
    },
    "market-news": {
      "command": "python",
      "args": ["/abs/path/to/market-intel-local/mcp_servers/news_server.py"]
    },
    "market-dashboard": {
      "command": "python",
      "args": ["/abs/path/to/market-intel-local/mcp_servers/dashboard_server.py"]
    }
  }
}
```

## Dashboard

Live Chart.js dashboard at `http://localhost:8080` (when `--serve` flag is used).

Shows: price + MA overlays, RSI panel, MACD histogram, volume bars,
news summary, sentiment score, BUY/HOLD/SELL signal badge.
Auto-refreshes every 60 seconds.

## File Layout

```
config.py              Model assignments (all Ollama, no API keys)
llm.py                 Shared Ollama tool-calling loop + JSON fallback
SPEC.md / AGENT.md / SKILL.md / MARKET.md   Spec files

agents/
  orchestrator.py      Coordinates pipeline (gemma4)
  researcher.py        Fetches market data (llama3.2)
  analyst.py           Technical indicators + signal (gemma4)
  summarizer.py        News + sentiment (llama3.2)
  dashboard_agent.py   Writes chart JSON (llama3.2)

skills/                Pure-Python skill functions (no LLM)
mcp_servers/           MCP stdio servers (no LLM)
dashboard/             FastAPI + Chart.js dark dashboard
output/reports/        Generated Markdown reports
```
