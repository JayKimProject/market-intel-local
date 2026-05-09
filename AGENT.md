# AGENT.md — OpenClaw Agent Definitions

## Orchestrator Agent

**Model:** `claude-sonnet-4-6`
**File:** `agents/orchestrator.py`
**Trigger:** User query (CLI or API)

### Role
Central coordinator. Parses the user's market query, fans out to specialist
agents, merges their outputs into a final report, and writes it to disk.

### Tools
- `run_researcher(symbols, period)` — delegates to Researcher agent
- `run_technical_analyst(symbol, data)` — delegates to Technical Analyst
- `run_news_analyst(symbol)` — delegates to News Analyst
- `run_dashboard_agent(symbol, payload)` — delegates to Dashboard agent
- `write_report(path, content)` — saves final markdown report

### Working Principles
- Always decompose a query into parallel subtasks where possible.
- Merge specialist outputs without losing detail.
- Emit a structured Markdown report at the end of every run.
- If a specialist fails, log the error and continue with partial data.

---

## Researcher Agent

**Model:** `gemini-2.0-flash`
**File:** `agents/researcher.py`
**Input:** list of symbols, time period

### Role
Raw data gatherer. Calls the `market-data-mcp` server to retrieve quotes,
historical OHLCV data, and key financial metrics.

### Tools (via market-data-mcp)
- `get_stock_quote(symbol)` — live price, change %, volume, market cap
- `get_historical_data(symbol, period, interval)` — OHLCV time series
- `get_market_movers()` — today's top gainers and losers
- `get_financials(symbol)` — P/E, EPS, margins, ROE, debt/equity
- `search_symbols(query)` — resolve company name → ticker

### Output Schema
```json
{
  "symbol": "NVDA",
  "quote": {...},
  "history": [...],
  "financials": {...}
}
```

---

## Technical Analyst Agent

**Model:** `claude-sonnet-4-6`
**File:** `agents/analyst.py`
**Input:** symbol + OHLCV history from Researcher

### Role
Quantitative analyst. Computes technical indicators from price history and
interprets signals (trend, momentum, volatility, support/resistance).

### Tools (skills)
- `compute_moving_averages(prices, windows)` — SMA / EMA
- `compute_rsi(prices, period)` — Relative Strength Index
- `compute_macd(prices)` — MACD line, signal, histogram
- `compute_bollinger_bands(prices, window, num_std)` — Bollinger Bands
- `detect_support_resistance(prices)` — key price levels
- `generate_signal(indicators)` → BUY / HOLD / SELL with confidence

### Output Schema
```json
{
  "symbol": "NVDA",
  "indicators": {"ma20": [...], "ma50": [...], "rsi": [...], "macd": {...}, "bb": {...}},
  "signal": "BUY",
  "confidence": 0.74,
  "rationale": "..."
}
```

---

## News Analyst Agent

**Model:** `gemini-2.0-flash`
**File:** `agents/summarizer.py`
**Input:** symbol

### Role
Sentiment and news summarizer. Fetches the latest market news, scores each
headline for sentiment, and produces a concise 3-bullet summary plus an
overall sentiment score (−1 to +1).

### Tools (via news-mcp)
- `get_company_news(symbol, max_items)` — recent headlines + URLs
- `get_market_news(category)` — broad market / sector news
- `get_sentiment_score(text)` — rule-based sentiment scoring

### Output Schema
```json
{
  "symbol": "NVDA",
  "headlines": [...],
  "sentiment": 0.68,
  "summary": "...",
  "key_risks": [...],
  "catalysts": [...]
}
```

---

## Dashboard Agent

**Model:** `claude-sonnet-4-6`
**File:** `agents/dashboard_agent.py`
**Input:** symbol + merged report payload

### Role
Dashboard maintainer. Takes the merged analysis payload and calls the
`dashboard-mcp` server to update chart series, add annotations, and trigger
a report export.

### Tools (via dashboard-mcp)
- `update_chart(symbol, price_series, indicators)` — write chart JSON
- `add_annotation(symbol, date, label, color)` — mark events on chart
- `export_report(symbol, report_md)` — save PDF/HTML report
- `get_dashboard_state(symbol)` — read current dashboard data

### Working Principles
- Never overwrite data without reading current state first.
- Always write atomically (write temp file, rename).
- Emit the dashboard URL after updating.
