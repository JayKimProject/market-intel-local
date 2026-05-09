# MARKET.md — Market Data Conventions

## Supported Symbols

Any valid Yahoo Finance ticker symbol. Examples:

| Category | Symbols |
|----------|---------|
| US Large Cap | AAPL, MSFT, NVDA, GOOGL, META, AMZN, TSLA, AMD |
| Indices | ^GSPC (S&P 500), ^DJI (Dow), ^IXIC (Nasdaq), ^VIX |
| ETFs | SPY, QQQ, IWM, GLD, TLT |
| Crypto | BTC-USD, ETH-USD, SOL-USD |
| Forex | EURUSD=X, GBPUSD=X, JPY=X |

## Periods & Intervals

| Period | Alias | Max Interval |
|--------|-------|-------------|
| 1 day | `1d` | `1m` |
| 5 days | `5d` | `5m` |
| 1 month | `1mo` | `1h` |
| 3 months | `3mo` | `1d` |
| 6 months | `6mo` | `1d` |
| 1 year | `1y` | `1wk` |
| 2 years | `2y` | `1wk` |
| 5 years | `5y` | `1mo` |

## Technical Indicator Defaults

| Indicator | Default Parameters |
|-----------|-------------------|
| SMA | windows = [20, 50, 200] |
| EMA | windows = [12, 26] |
| RSI | period = 14 |
| MACD | fast = 12, slow = 26, signal = 9 |
| Bollinger Bands | window = 20, std = 2.0 |

## Signal Thresholds

| Condition | Signal |
|-----------|--------|
| RSI < 30 | Oversold → BUY bias |
| RSI > 70 | Overbought → SELL bias |
| MACD histogram > 0 and rising | Bullish momentum |
| Price > MA20 > MA50 | Uptrend |
| Price < MA20 < MA50 | Downtrend |

## Sentiment Scale

- **+1.0** — extremely bullish
- **+0.5** — moderately bullish
- **0.0** — neutral
- **−0.5** — moderately bearish
- **−1.0** — extremely bearish

## Data Sources

| Source | Library | Rate Limit | Auth Required |
|--------|---------|------------|---------------|
| Yahoo Finance | `yfinance` | ~2000 req/hr | No |
| Yahoo News | `yfinance` | ~500 req/hr | No |
| RSS Feeds | `feedparser` | Unlimited | No |
| Alpha Vantage | `requests` | 25 req/day (free) | API key optional |
