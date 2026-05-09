# SKILL.md — OpenClaw Skill Library

Each skill is a Python file in `skills/` with:
- Module-level docstring: `Skill: <name>\n<description>`
- Fully typed functions with docstrings
- `SKILL_META` dict at the module level

---

## market_data

**File:** `skills/market_data.py`
**Tags:** data, finance, yfinance

| Function | Signature | Description |
|----------|-----------|-------------|
| `get_quote` | `(symbol: str) → dict` | Live price, change, volume |
| `get_history` | `(symbol: str, period: str, interval: str) → list[dict]` | OHLCV records |
| `get_financials` | `(symbol: str) → dict` | Key financial ratios |
| `get_movers` | `(symbols: list[str]) → dict` | Gainers / losers from watchlist |
| `search_symbol` | `(query: str) → str \| None` | Name → ticker mapping |

---

## technical_indicators

**File:** `skills/technical_indicators.py`
**Tags:** analysis, quant, signals

| Function | Signature | Description |
|----------|-----------|-------------|
| `sma` | `(prices: list[float], window: int) → list[float \| None]` | Simple moving average |
| `ema` | `(prices: list[float], window: int) → list[float \| None]` | Exponential moving average |
| `rsi` | `(prices: list[float], period: int = 14) → list[float \| None]` | RSI 0–100 |
| `macd` | `(prices: list[float]) → dict[str, list]` | MACD line, signal, histogram |
| `bollinger_bands` | `(prices: list[float], window: int = 20, num_std: float = 2.0) → dict` | Upper/mid/lower bands |
| `support_resistance` | `(prices: list[float], tolerance: float = 0.02) → dict` | Key levels |
| `generate_signal` | `(rsi_val: float, macd_hist: float, price_vs_ma: float) → dict` | BUY/HOLD/SELL + confidence |

---

## news_fetch

**File:** `skills/news_fetch.py`
**Tags:** news, sentiment, nlp

| Function | Signature | Description |
|----------|-----------|-------------|
| `fetch_yahoo_news` | `(symbol: str, max_items: int = 10) → list[dict]` | Yahoo Finance ticker news |
| `fetch_rss` | `(url: str, max_items: int = 10) → list[dict]` | Parse any RSS feed |
| `score_sentiment` | `(text: str) → float` | Rule-based sentiment −1 to +1 |
| `summarize_headlines` | `(headlines: list[str]) → str` | Top-3 bullet summary |

---

## chart_utils

**File:** `skills/chart_utils.py`
**Tags:** visualization, dashboard, chartjs

| Function | Signature | Description |
|----------|-----------|-------------|
| `build_price_dataset` | `(history: list[dict]) → dict` | Chart.js dataset for price line |
| `build_indicator_datasets` | `(dates: list[str], indicators: dict) → list[dict]` | Dataset list for overlays |
| `build_volume_dataset` | `(history: list[dict]) → dict` | Volume bar dataset |
| `make_annotation` | `(date: str, label: str, color: str) → dict` | Chart.js annotation object |
| `merge_dashboard_payload` | `(symbol: str, history, indicators, news) → dict` | Full JSON for dashboard |

---

## report_gen

**File:** `skills/report_gen.py`
**Tags:** reporting, markdown, export

| Function | Signature | Description |
|----------|-----------|-------------|
| `render_report` | `(symbol, quote, technicals, news_result) → str` | Full Markdown report |
| `render_summary_table` | `(rows: list[dict]) → str` | Markdown table from dicts |
| `save_report` | `(content: str, symbol: str, out_dir: str) → str` | Write to disk, return path |
