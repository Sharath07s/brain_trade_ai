"""
stock_data_service.py – High-level stock data retrieval backed by Supabase.

This module wraps database_service and adds:
  • Symbol / stock_id resolution caching
  • Historical data formatted for the AI engine and TradingView charts
  • Multi-stock comparison helpers
  • Lightweight in-memory caching (TTL-based) to avoid repeated DB hits
"""

import logging
import time
import threading
from typing import Any

from database.database_service import (
    fetch_all_stocks,
    fetch_stock_by_symbol,
    fetch_latest_price,
    fetch_price_history,
    fetch_all_price_history,
    fetch_ohlcv,
    fetch_dividends_and_splits,
    fetch_multiple_stocks_latest,
    fetch_multiple_stocks_history,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# In-memory TTL cache (thread-safe)
# ---------------------------------------------------------------------------
_cache: dict[str, dict] = {}
_cache_lock = threading.Lock()

SYMBOLS_CACHE_TTL = 300        # 5 min  – stock list rarely changes
HISTORY_CACHE_TTL = 60         # 1 min  – recent pages
LATEST_PRICE_CACHE_TTL = 30    # 30 sec – near-real-time latest


def _cache_get(key: str) -> Any | None:
    with _cache_lock:
        entry = _cache.get(key)
        if entry and time.time() - entry["ts"] < entry["ttl"]:
            return entry["data"]
    return None


def _cache_set(key: str, data: Any, ttl: float) -> None:
    with _cache_lock:
        _cache[key] = {"data": data, "ts": time.time(), "ttl": ttl}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_all_symbols(active_only: bool = True) -> list[dict]:
    """
    Return all available stock symbols from the DB.

    Returns a list of:
        {symbol, company_name, exchange, sector, stock_id}
    """
    cache_key = f"all_symbols:{active_only}"
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached

    stocks = fetch_all_stocks(active_only=active_only)
    result = [
        {
            "symbol":       s["symbol"],
            "company_name": s.get("company_name", s["symbol"]),
            "exchange":     s.get("exchange", "NSE"),
            "sector":       s.get("sector", ""),
            "stock_id":     s["stock_id"],
        }
        for s in stocks
    ]
    _cache_set(cache_key, result, SYMBOLS_CACHE_TTL)
    return result


def get_stock_details(symbol: str) -> dict | None:
    """
    Return metadata for a single stock (sector, exchange, etc.).
    Returns None if the symbol is not found.
    """
    cache_key = f"stock_details:{symbol.upper()}"
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached

    row = fetch_stock_by_symbol(symbol)
    _cache_set(cache_key, row, SYMBOLS_CACHE_TTL)
    return row


def get_latest_price(symbol: str) -> dict | None:
    """
    Return the most recent OHLCV record for a stock.
    Returns None if not found.
    """
    cache_key = f"latest:{symbol.upper()}"
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached

    row = fetch_latest_price(symbol)
    if row:
        _cache_set(cache_key, row, LATEST_PRICE_CACHE_TTL)
    return row


def get_history_for_ai(
    symbol: str,
    start_date: str | None = None,
    end_date: str | None = None,
    limit: int = 365,
) -> list[dict]:
    """
    Return up to ``limit`` daily OHLCV bars formatted for the AI engine.

    Each bar:
        {time, open, high, low, close, volume}

    ``time`` is an ISO date string (``"YYYY-MM-DD"``) matching the format
    expected by TradingView lightweight-charts and the existing AI engine.
    """
    cache_key = f"ai_history:{symbol.upper()}:{start_date}:{end_date}:{limit}"
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached

    # Fetch one page; for the AI engine we typically want ≤365 bars
    page_size = min(limit, 500)
    result = fetch_ohlcv(symbol, start_date=start_date, end_date=end_date, page_size=page_size)
    rows = result["data"]

    # If limit < 500 and there might be more data, take the last N rows
    if len(rows) == page_size and not end_date:
        # Fetch all and slice last 'limit' rows (chronological order preserved)
        rows = fetch_all_price_history(symbol, start_date, end_date)[-limit:]

    bars = [
        {
            "time":   row["date"],
            "open":   float(row["open"])   if row["open"]   is not None else None,
            "high":   float(row["high"])   if row["high"]   is not None else None,
            "low":    float(row["low"])    if row["low"]    is not None else None,
            "close":  float(row["close"])  if row["close"]  is not None else None,
            "volume": int(row["volume"])   if row["volume"] is not None else 0,
        }
        for row in rows
        if row.get("close") is not None
    ]

    _cache_set(cache_key, bars, HISTORY_CACHE_TTL)
    return bars


def get_paginated_history(
    symbol: str,
    start_date: str | None = None,
    end_date: str | None = None,
    page: int = 1,
    page_size: int = 500,
) -> dict[str, Any]:
    """
    Return one page of full price history (OHLCV + dividends + splits + flags).
    """
    cache_key = f"paged:{symbol.upper()}:{start_date}:{end_date}:{page}:{page_size}"
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached

    result = fetch_price_history(symbol, start_date, end_date, page=page, page_size=page_size)
    _cache_set(cache_key, result, HISTORY_CACHE_TTL)
    return result


def get_ohlcv(
    symbol: str,
    start_date: str | None = None,
    end_date: str | None = None,
    page: int = 1,
    page_size: int = 500,
) -> dict[str, Any]:
    """Return one page of OHLCV data for a stock."""
    cache_key = f"ohlcv:{symbol.upper()}:{start_date}:{end_date}:{page}:{page_size}"
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached

    result = fetch_ohlcv(symbol, start_date, end_date, page=page, page_size=page_size)
    _cache_set(cache_key, result, HISTORY_CACHE_TTL)
    return result


def get_dividends_and_splits(symbol: str) -> list[dict]:
    """Return dividend and stock-split events for a stock."""
    cache_key = f"div_split:{symbol.upper()}"
    cached = _cache_get(cache_key)
    if cached is not None:
        return cached

    rows = fetch_dividends_and_splits(symbol)
    _cache_set(cache_key, rows, SYMBOLS_CACHE_TTL)
    return rows


def get_multiple_latest(symbols: list[str]) -> list[dict]:
    """Return the latest price record for each symbol in the list."""
    return fetch_multiple_stocks_latest(symbols)


def get_comparison_history(
    symbols: list[str],
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict[str, list[dict]]:
    """
    Return AI-formatted history for each symbol keyed by symbol.
    Useful for multi-stock comparison.
    """
    result: dict[str, list[dict]] = {}
    for sym in symbols:
        result[sym] = get_history_for_ai(sym, start_date, end_date)
    return result


def build_price_data_for_engine(symbol: str, timeframe: str = "1M") -> dict:
    """
    Build the ``price_data`` dict expected by the existing AI engine
    (``services/ai_engine.py``), sourced from Supabase instead of yfinance.

    This is a **drop-in replacement** for ``get_real_time_stock()`` for the
    historical data portion.  Live/intraday data still comes from yfinance.

    Args:
        symbol:    Stock symbol.
        timeframe: ``"1M"`` → ~30 bars, ``"3M"`` → ~90, ``"1Y"`` → ~252.

    Returns:
        dict with keys: symbol, name, current_price, open, high, low, volume,
                        sector, exchange, currency, history
    """
    limit_map = {"1D": 1, "5D": 5, "1M": 30, "3M": 90, "6M": 180, "1Y": 252, "ALL": 2000}
    limit = limit_map.get(timeframe.upper(), 30)

    bars = get_history_for_ai(symbol, limit=limit)
    details = get_stock_details(symbol) or {}
    latest = get_latest_price(symbol)

    if not bars and not latest:
        return {"error": f"No data found for {symbol}"}

    current_price = float(latest["close"]) if latest else (bars[-1]["close"] if bars else 0)
    open_price    = float(latest["open"])  if latest else (bars[-1]["open"]  if bars else 0)
    high_price    = float(latest["high"])  if latest else (bars[-1]["high"]  if bars else 0)
    low_price     = float(latest["low"])   if latest else (bars[-1]["low"]   if bars else 0)
    volume        = int(latest["volume"])  if latest else (bars[-1]["volume"] if bars else 0)

    return {
        "symbol":        symbol,
        "yahoo_symbol":  symbol,
        "name":          details.get("company_name", symbol),
        "current_price": current_price,
        "open":          open_price,
        "high":          high_price,
        "low":           low_price,
        "volume":        volume,
        "sector":        details.get("sector", "N/A"),
        "exchange":      details.get("exchange", "NSE"),
        "currency":      "INR",
        "history":       bars,
        # Fields not in DB default to None
        "market_cap":    None,
        "pe_ratio":      None,
        "52_week_high":  None,
        "52_week_low":   None,
    }
