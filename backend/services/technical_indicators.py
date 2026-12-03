"""
technical_indicators.py – Full technical analysis on historical OHLCV data.

All functions accept a list of bar dicts with keys:
    {time, open, high, low, close, volume}

They return structured dicts suitable for direct API responses or for feeding
into the AI engine.
"""

import math
import statistics
from typing import Any


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _closes(bars: list[dict]) -> list[float]:
    return [b["close"] for b in bars if b.get("close") is not None]


def _volumes(bars: list[dict]) -> list[float]:
    return [float(b.get("volume", 0)) for b in bars]


def _ema_series(values: list[float], period: int) -> list[float]:
    """Full EMA series (same length as input, None for first period-1 values)."""
    if len(values) < period:
        return [None] * len(values)  # type: ignore[list-item]
    multiplier = 2 / (period + 1)
    result: list[float | None] = [None] * (period - 1)
    seed = sum(values[:period]) / period
    result.append(seed)
    for v in values[period:]:
        result.append((v - result[-1]) * multiplier + result[-1])  # type: ignore[operator]
    return result  # type: ignore[return-value]


def _ema_scalar(values: list[float], period: int) -> float:
    """Return only the final EMA value."""
    if len(values) < period:
        return values[-1] if values else 0.0
    multiplier = 2 / (period + 1)
    ema = sum(values[:period]) / period
    for v in values[period:]:
        ema = (v - ema) * multiplier + ema
    return ema


# ---------------------------------------------------------------------------
# Simple Moving Average
# ---------------------------------------------------------------------------

def sma(bars: list[dict], period: int = 20) -> dict[str, Any]:
    """
    Compute SMA for a given period.

    Returns:
        {period, values: list[{date, sma}], current_sma}
    """
    closes = _closes(bars)
    dates  = [b["time"] for b in bars if b.get("close") is not None]

    if len(closes) < period:
        return {"period": period, "values": [], "current_sma": None}

    values = []
    for i in range(period - 1, len(closes)):
        window = closes[i - period + 1 : i + 1]
        values.append({"date": dates[i], "sma": round(sum(window) / period, 4)})

    return {
        "period":      period,
        "values":      values,
        "current_sma": values[-1]["sma"] if values else None,
    }


# ---------------------------------------------------------------------------
# Exponential Moving Average
# ---------------------------------------------------------------------------

def ema(bars: list[dict], period: int = 20) -> dict[str, Any]:
    """
    Compute EMA for a given period.

    Returns:
        {period, values: list[{date, ema}], current_ema}
    """
    closes = _closes(bars)
    dates  = [b["time"] for b in bars if b.get("close") is not None]

    series = _ema_series(closes, period)
    values = [
        {"date": dates[i], "ema": round(v, 4)}
        for i, v in enumerate(series)
        if v is not None
    ]

    return {
        "period":      period,
        "values":      values,
        "current_ema": values[-1]["ema"] if values else None,
    }


# ---------------------------------------------------------------------------
# RSI
# ---------------------------------------------------------------------------

def rsi(bars: list[dict], period: int = 14) -> dict[str, Any]:
    """
    Compute RSI using the Wilder smoothing method.

    Returns:
        {period, values: list[{date, rsi}], current_rsi}
    """
    closes = _closes(bars)
    dates  = [b["time"] for b in bars if b.get("close") is not None]

    if len(closes) < period + 1:
        return {"period": period, "values": [], "current_rsi": None}

    gains = [max(closes[i] - closes[i - 1], 0.0) for i in range(1, len(closes))]
    losses = [abs(min(closes[i] - closes[i - 1], 0.0)) for i in range(1, len(closes))]

    # Initial averages (Wilder's method starts with simple average)
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period

    rsi_values: list[dict] = []

    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period
        rs = avg_gain / avg_loss if avg_loss != 0 else float("inf")
        rsi_val = 100.0 if avg_loss == 0 else 100.0 - (100.0 / (1.0 + rs))
        rsi_values.append({"date": dates[i + 1], "rsi": round(rsi_val, 2)})

    return {
        "period":      period,
        "values":      rsi_values,
        "current_rsi": rsi_values[-1]["rsi"] if rsi_values else None,
    }


# ---------------------------------------------------------------------------
# MACD
# ---------------------------------------------------------------------------

def macd(
    bars: list[dict],
    fast: int = 12,
    slow: int = 26,
    signal_period: int = 9,
) -> dict[str, Any]:
    """
    Compute MACD line, signal line, and histogram.

    Returns:
        {fast, slow, signal_period,
         values: list[{date, macd, signal, histogram}],
         current: {macd, signal, histogram}}
    """
    closes = _closes(bars)
    dates  = [b["time"] for b in bars if b.get("close") is not None]

    if len(closes) < slow + signal_period:
        return {
            "fast": fast, "slow": slow, "signal_period": signal_period,
            "values": [], "current": {"macd": None, "signal": None, "histogram": None},
        }

    ema_fast_series   = _ema_series(closes, fast)
    ema_slow_series   = _ema_series(closes, slow)

    # MACD line = ema_fast - ema_slow (only where both are defined)
    macd_line: list[float | None] = []
    macd_dates: list[str] = []
    for i, (f, s) in enumerate(zip(ema_fast_series, ema_slow_series)):
        if f is not None and s is not None:
            macd_line.append(f - s)
            macd_dates.append(dates[i])

    if not macd_line:
        return {
            "fast": fast, "slow": slow, "signal_period": signal_period,
            "values": [], "current": {"macd": None, "signal": None, "histogram": None},
        }

    # Signal line = EMA of MACD line
    signal_line = _ema_series(macd_line, signal_period)  # type: ignore[arg-type]

    values = []
    for i, (m, sig) in enumerate(zip(macd_line, signal_line)):
        if sig is not None and m is not None:
            hist = m - sig
            values.append({
                "date":      macd_dates[i],
                "macd":      round(m, 4),
                "signal":    round(sig, 4),
                "histogram": round(hist, 4),
            })

    current = values[-1] if values else {"macd": None, "signal": None, "histogram": None}

    return {
        "fast":          fast,
        "slow":          slow,
        "signal_period": signal_period,
        "values":        values,
        "current":       current,
    }


# ---------------------------------------------------------------------------
# Volatility
# ---------------------------------------------------------------------------

def volatility(bars: list[dict], period: int = 20) -> dict[str, Any]:
    """
    Compute rolling volatility (annualised standard deviation of daily returns)
    and Average True Range (ATR).

    Returns:
        {period, annualised_vol_pct, atr, daily_returns: list[{date, return_pct}]}
    """
    closes = _closes(bars)
    dates  = [b["time"] for b in bars if b.get("close") is not None]

    if len(closes) < 2:
        return {"period": period, "annualised_vol_pct": None, "atr": None, "daily_returns": []}

    daily_returns = []
    for i in range(1, len(closes)):
        ret = (closes[i] - closes[i - 1]) / closes[i - 1] * 100
        daily_returns.append({"date": dates[i], "return_pct": round(ret, 4)})

    # Rolling window on the last `period` returns
    window_returns = [r["return_pct"] for r in daily_returns[-period:]]
    ann_vol = None
    if len(window_returns) >= 2:
        std_dev = statistics.stdev(window_returns)
        ann_vol = round(std_dev * math.sqrt(252), 4)   # annualise assuming 252 trading days

    # ATR
    atr_val = None
    if len(bars) >= 2:
        true_ranges = []
        valid_bars = [b for b in bars if b.get("close") is not None]
        for i in range(1, len(valid_bars)):
            h = valid_bars[i]["high"] or 0
            l = valid_bars[i]["low"]  or 0
            pc = valid_bars[i - 1]["close"] or 0
            true_ranges.append(max(h - l, abs(h - pc), abs(l - pc)))
        recent_tr = true_ranges[-period:] if len(true_ranges) >= period else true_ranges
        atr_val = round(sum(recent_tr) / len(recent_tr), 4) if recent_tr else None

    return {
        "period":              period,
        "annualised_vol_pct":  ann_vol,
        "atr":                 atr_val,
        "daily_returns":       daily_returns,
    }


# ---------------------------------------------------------------------------
# Volume analysis
# ---------------------------------------------------------------------------

def volume_analysis(bars: list[dict], period: int = 20) -> dict[str, Any]:
    """
    Return rolling average volume, current volume, and volume strength ratio.

    Returns:
        {average_volume, current_volume, volume_strength, trend}
    """
    vols = _volumes(bars)
    if not vols:
        return {"average_volume": None, "current_volume": None, "volume_strength": None, "trend": "unknown"}

    window = vols[-period:] if len(vols) >= period else vols
    avg_vol = sum(window) / len(window)
    cur_vol = vols[-1]
    strength = round(cur_vol / avg_vol, 4) if avg_vol > 0 else 1.0

    trend = "high" if strength > 1.3 else "low" if strength < 0.7 else "normal"

    return {
        "average_volume":  round(avg_vol, 0),
        "current_volume":  int(cur_vol),
        "volume_strength": strength,
        "trend":           trend,
    }


# ---------------------------------------------------------------------------
# Convenience: compute all indicators in one call
# ---------------------------------------------------------------------------

def compute_all_indicators(bars: list[dict]) -> dict[str, Any]:
    """
    Run SMA-20/50/100/200, EMA-12/20/26/50, RSI-14, MACD(12,26,9),
    volatility(20), and volume analysis in one call.

    Returns a combined dict keyed by indicator name.
    """
    if not bars:
        return {}

    return {
        "sma_20":          sma(bars, 20),
        "sma_50":          sma(bars, 50),
        "sma_100":         sma(bars, 100),
        "sma_200":         sma(bars, 200),
        "ema_12":          ema(bars, 12),
        "ema_20":          ema(bars, 20),
        "ema_26":          ema(bars, 26),
        "ema_50":          ema(bars, 50),
        "rsi_14":          rsi(bars, 14),
        "macd":            macd(bars),
        "volatility":      volatility(bars, 20),
        "volume_analysis": volume_analysis(bars, 20),
    }


def get_indicator_summary(bars: list[dict]) -> dict[str, Any]:
    """
    Return a compact summary dict with only the *current* (latest) values of
    each indicator – ideal for dashboard widgets and AI signal inputs.

    Each indicator group is computed once and destructured to avoid the
    6× redundant re-computation that occurred in the original naive version.
    """
    if not bars:
        return {}

    # Compute each group exactly once
    _sma20   = sma(bars, 20)
    _sma50   = sma(bars, 50)
    _sma100  = sma(bars, 100)
    _sma200  = sma(bars, 200)
    _ema12   = ema(bars, 12)
    _ema20   = ema(bars, 20)
    _ema26   = ema(bars, 26)
    _ema50   = ema(bars, 50)
    _rsi14   = rsi(bars, 14)
    _macd    = macd(bars)
    _vol     = volatility(bars, 20)
    _volana  = volume_analysis(bars, 20)

    return {
        "sma_20":             _sma20.get("current_sma"),
        "sma_50":             _sma50.get("current_sma"),
        "sma_100":            _sma100.get("current_sma"),
        "sma_200":            _sma200.get("current_sma"),
        "ema_12":             _ema12.get("current_ema"),
        "ema_20":             _ema20.get("current_ema"),
        "ema_26":             _ema26.get("current_ema"),
        "ema_50":             _ema50.get("current_ema"),
        "rsi":                _rsi14.get("current_rsi"),
        "macd_line":          _macd["current"].get("macd"),
        "macd_signal":        _macd["current"].get("signal"),
        "macd_histogram":     _macd["current"].get("histogram"),
        "annualised_vol_pct": _vol.get("annualised_vol_pct"),
        "atr":                _vol.get("atr"),
        "volume_strength":    _volana.get("volume_strength"),
        "volume_trend":       _volana.get("trend"),
    }
