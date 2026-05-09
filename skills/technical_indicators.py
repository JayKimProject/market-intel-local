"""Skill: technical_indicators
Compute technical analysis indicators from price series."""

from __future__ import annotations

import math
from typing import Any


def sma(prices: list[float], window: int) -> list[float | None]:
    """Simple moving average; leading values are None until window fills."""
    result: list[float | None] = [None] * (window - 1)
    for i in range(window - 1, len(prices)):
        result.append(round(sum(prices[i - window + 1:i + 1]) / window, 4))
    return result


def ema(prices: list[float], window: int) -> list[float | None]:
    """Exponential moving average."""
    if len(prices) < window:
        return [None] * len(prices)
    k = 2 / (window + 1)
    result: list[float | None] = [None] * (window - 1)
    current = sum(prices[:window]) / window
    result.append(round(current, 4))
    for price in prices[window:]:
        current = price * k + current * (1 - k)
        result.append(round(current, 4))
    return result


def rsi(prices: list[float], period: int = 14) -> list[float | None]:
    """Relative Strength Index (0–100). None for the first `period` values."""
    if len(prices) <= period:
        return [None] * len(prices)
    result: list[float | None] = [None] * period
    gains, losses = [], []
    for i in range(1, period + 1):
        d = prices[i] - prices[i - 1]
        gains.append(max(d, 0))
        losses.append(max(-d, 0))
    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period
    for i in range(period, len(prices) - 1):
        d = prices[i + 1] - prices[i]
        avg_gain = (avg_gain * (period - 1) + max(d, 0)) / period
        avg_loss = (avg_loss * (period - 1) + max(-d, 0)) / period
        if avg_loss == 0:
            result.append(100.0)
        else:
            rs = avg_gain / avg_loss
            result.append(round(100 - 100 / (1 + rs), 2))
    result.append(None)  # align length
    return result


def macd(prices: list[float], fast: int = 12, slow: int = 26, signal: int = 9) -> dict[str, list]:
    """MACD line, signal line, and histogram."""
    ema_fast = ema(prices, fast)
    ema_slow = ema(prices, slow)
    macd_line = [
        round(f - s, 4) if f is not None and s is not None else None
        for f, s in zip(ema_fast, ema_slow)
    ]
    valid = [v for v in macd_line if v is not None]
    sig_raw = ema(valid, signal)
    # Re-align signal with full length
    offset = len(macd_line) - len(valid)
    signal_line: list[float | None] = [None] * (offset + signal - 1) + sig_raw[signal - 1:]
    histogram = [
        round(m - s, 4) if m is not None and s is not None else None
        for m, s in zip(macd_line, signal_line)
    ]
    return {"macd": macd_line, "signal": signal_line, "histogram": histogram}


def bollinger_bands(
    prices: list[float], window: int = 20, num_std: float = 2.0
) -> dict[str, list]:
    """Upper, middle (SMA), and lower Bollinger Bands."""
    mid = sma(prices, window)
    upper: list[float | None] = []
    lower: list[float | None] = []
    for i, m in enumerate(mid):
        if m is None:
            upper.append(None)
            lower.append(None)
        else:
            window_prices = prices[i - window + 1:i + 1]
            std = math.sqrt(sum((p - m) ** 2 for p in window_prices) / window)
            upper.append(round(m + num_std * std, 4))
            lower.append(round(m - num_std * std, 4))
    return {"upper": upper, "mid": mid, "lower": lower}


def support_resistance(prices: list[float], tolerance: float = 0.02) -> dict[str, list[float]]:
    """Identify key support and resistance levels via local extrema clustering."""
    if len(prices) < 5:
        return {"support": [], "resistance": []}
    highs, lows = [], []
    for i in range(2, len(prices) - 2):
        if prices[i] > prices[i-1] and prices[i] > prices[i+1]:
            highs.append(prices[i])
        if prices[i] < prices[i-1] and prices[i] < prices[i+1]:
            lows.append(prices[i])

    def cluster(levels: list[float]) -> list[float]:
        if not levels:
            return []
        levels = sorted(levels)
        clusters: list[list[float]] = [[levels[0]]]
        for lvl in levels[1:]:
            if abs(lvl - clusters[-1][-1]) / clusters[-1][-1] <= tolerance:
                clusters[-1].append(lvl)
            else:
                clusters.append([lvl])
        return [round(sum(c) / len(c), 2) for c in clusters]

    return {"support": cluster(lows), "resistance": cluster(highs)}


def generate_signal(
    rsi_val: float | None,
    macd_hist: float | None,
    price_vs_ma20: float | None,
) -> dict[str, Any]:
    """Generate BUY / HOLD / SELL signal with confidence 0–1."""
    score = 0.0
    reasons = []
    if rsi_val is not None:
        if rsi_val < 30:
            score += 0.4
            reasons.append(f"RSI {rsi_val:.1f} oversold")
        elif rsi_val > 70:
            score -= 0.4
            reasons.append(f"RSI {rsi_val:.1f} overbought")
        else:
            reasons.append(f"RSI {rsi_val:.1f} neutral")
    if macd_hist is not None:
        if macd_hist > 0:
            score += 0.35
            reasons.append("MACD histogram positive")
        else:
            score -= 0.35
            reasons.append("MACD histogram negative")
    if price_vs_ma20 is not None:
        if price_vs_ma20 > 0:
            score += 0.25
            reasons.append("Price above MA20")
        else:
            score -= 0.25
            reasons.append("Price below MA20")
    if score > 0.3:
        verdict, confidence = "BUY", min(score, 1.0)
    elif score < -0.3:
        verdict, confidence = "SELL", min(-score, 1.0)
    else:
        verdict, confidence = "HOLD", 0.5
    return {"signal": verdict, "confidence": round(confidence, 2), "reasons": reasons}


SKILL_META = {
    "name": "technical_indicators",
    "version": "1.0.0",
    "description": "Compute technical analysis indicators (SMA, EMA, RSI, MACD, Bollinger Bands)",
    "author": "openclaw-agent",
    "tags": ["analysis", "quant", "signals"],
}
