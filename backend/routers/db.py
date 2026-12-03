"""
routers/db.py – REST endpoints that expose the Supabase stock database.

All heavy lifting is delegated to services/stock_data_service.py and
services/technical_indicators.py.  This router NEVER touches the DB directly.

Rate limiting: slowapi (60 req/min by default, 30/min for heavy indicator
calls, 20/min for multi-stock comparison history). Falls back gracefully if
slowapi is not installed.

Endpoints:
  GET /db/status                       – connection health check
  GET /db/symbols                      – list all available stock symbols
  GET /db/stock/{symbol}               – stock metadata
  GET /db/stock/{symbol}/latest        – most recent OHLCV record
  GET /db/stock/{symbol}/history       – paginated daily history
  GET /db/stock/{symbol}/ohlcv         – paginated OHLCV (lighter payload)
  GET /db/stock/{symbol}/dividends     – dividend & split events
  GET /db/stock/{symbol}/indicators    – full technical indicator set
  GET /db/stock/{symbol}/indicator-summary – compact indicator snapshot
  GET /db/compare                      – compare multiple stocks
  GET /db/compare/history              – multi-stock history
"""

from fastapi import APIRouter, Query, HTTPException, Request
from typing import Optional

from database.supabase_client import is_connected
from services.stock_data_service import (
    get_all_symbols,
    get_stock_details,
    get_latest_price,
    get_paginated_history,
    get_ohlcv,
    get_dividends_and_splits,
    get_history_for_ai,
    get_multiple_latest,
    get_comparison_history,
)
from services.technical_indicators import (
    compute_all_indicators,
    get_indicator_summary,
)

# ---------------------------------------------------------------------------
# Optional rate limiting (slowapi)
# ---------------------------------------------------------------------------
try:
    from slowapi import Limiter
    from slowapi.util import get_remote_address
    _limiter = Limiter(key_func=get_remote_address)
    _RATE_AVAILABLE = True
except ImportError:
    _limiter = None
    _RATE_AVAILABLE = False


def _rate_limit(limit: str):
    """Decorator factory — no-op when slowapi is unavailable."""
    def decorator(fn):
        if _RATE_AVAILABLE and _limiter:
            return _limiter.limit(limit)(fn)
        return fn
    return decorator


router = APIRouter()


# ---------------------------------------------------------------------------
# Health / status
# ---------------------------------------------------------------------------

@router.get("/status")
def db_status():
    """Return Supabase connection status."""
    connected = is_connected()
    return {
        "connected": connected,
        "status":    "ok" if connected else "unavailable",
        "message": (
            "Supabase database connection is active."
            if connected
            else "Supabase credentials not configured. Check SUPABASE_URL / SUPABASE_KEY."
        ),
        "rate_limiting": _RATE_AVAILABLE,
    }


# ---------------------------------------------------------------------------
# Stock symbols
# ---------------------------------------------------------------------------

@router.get("/symbols")
def list_symbols(active_only: bool = Query(True, description="Filter to active stocks only")):
    """Return all available stock symbols from the database."""
    symbols = get_all_symbols(active_only=active_only)
    return {"count": len(symbols), "symbols": symbols}


# ---------------------------------------------------------------------------
# Single stock endpoints
# ---------------------------------------------------------------------------

@router.get("/stock/{symbol}")
def stock_details(symbol: str):
    """Return metadata for a single stock (sector, exchange, etc.)."""
    details = get_stock_details(symbol.upper())
    if not details:
        raise HTTPException(status_code=404, detail=f"Stock '{symbol}' not found in database.")
    return details


@router.get("/stock/{symbol}/latest")
def latest_price(symbol: str):
    """Return the most recent daily price record for a stock."""
    row = get_latest_price(symbol.upper())
    if not row:
        raise HTTPException(status_code=404, detail=f"No price data found for '{symbol}'.")
    return row


@router.get("/stock/{symbol}/history")
@_rate_limit("60/minute")
def price_history(
    request:    Request,
    symbol:     str,
    start_date: Optional[str] = Query(None, description="Start date YYYY-MM-DD (inclusive)"),
    end_date:   Optional[str] = Query(None, description="End date YYYY-MM-DD (inclusive)"),
    page:       int           = Query(1,    ge=1, description="Page number (1-based)"),
    page_size:  int           = Query(500,  ge=1, le=1000, description="Rows per page"),
):
    """Return paginated daily price history for one stock."""
    return get_paginated_history(symbol.upper(), start_date, end_date, page=page, page_size=page_size)


@router.get("/stock/{symbol}/ohlcv")
@_rate_limit("60/minute")
def ohlcv_data(
    request:    Request,
    symbol:     str,
    start_date: Optional[str] = Query(None),
    end_date:   Optional[str] = Query(None),
    page:       int           = Query(1,   ge=1),
    page_size:  int           = Query(500, ge=1, le=1000),
):
    """Return paginated OHLCV data (lighter payload – excludes dividends / flags)."""
    return get_ohlcv(symbol.upper(), start_date, end_date, page=page, page_size=page_size)


@router.get("/stock/{symbol}/dividends")
def dividends_splits(symbol: str):
    """Return dividend payment and stock-split events for a stock."""
    events = get_dividends_and_splits(symbol.upper())
    return {"symbol": symbol.upper(), "count": len(events), "events": events}


# ---------------------------------------------------------------------------
# Technical indicators
# ---------------------------------------------------------------------------

@router.get("/stock/{symbol}/indicators")
@_rate_limit("30/minute")
def all_indicators(
    request:    Request,
    symbol:     str,
    start_date: Optional[str] = Query(None),
    end_date:   Optional[str] = Query(None),
    limit:      int           = Query(365, ge=10, le=2000),
):
    """
    Return full SMA, EMA, RSI, MACD, volatility, and volume analysis series
    computed from historical data.
    """
    bars = get_history_for_ai(symbol.upper(), start_date, end_date, limit=limit)
    if not bars:
        raise HTTPException(status_code=404, detail=f"No historical data found for '{symbol}'.")
    return {
        "symbol":     symbol.upper(),
        "bar_count":  len(bars),
        "indicators": compute_all_indicators(bars),
    }


@router.get("/stock/{symbol}/indicator-summary")
@_rate_limit("60/minute")
def indicator_summary(
    request:    Request,
    symbol:     str,
    start_date: Optional[str] = Query(None),
    end_date:   Optional[str] = Query(None),
    limit:      int           = Query(200, ge=10, le=2000),
):
    """
    Return a compact summary of the latest indicator values only.
    Faster and lighter than the full indicators endpoint.
    """
    bars = get_history_for_ai(symbol.upper(), start_date, end_date, limit=limit)
    if not bars:
        raise HTTPException(status_code=404, detail=f"No historical data found for '{symbol}'.")
    return {
        "symbol":    symbol.upper(),
        "bar_count": len(bars),
        "summary":   get_indicator_summary(bars),
    }


# ---------------------------------------------------------------------------
# Multi-stock comparison
# ---------------------------------------------------------------------------

@router.get("/compare")
def compare_latest(
    symbols: str = Query(..., description="Comma-separated list of symbols, e.g. RELIANCE.NS,TCS.NS"),
):
    """Return the latest price record for multiple stocks side by side."""
    sym_list = [s.strip().upper() for s in symbols.split(",") if s.strip()]
    if not sym_list:
        raise HTTPException(status_code=400, detail="Provide at least one symbol.")
    if len(sym_list) > 20:
        raise HTTPException(status_code=400, detail="Maximum 20 symbols per request.")
    rows = get_multiple_latest(sym_list)
    return {"symbols": sym_list, "count": len(rows), "data": rows}


@router.get("/compare/history")
@_rate_limit("20/minute")
def compare_history(
    request:    Request,
    symbols:    str           = Query(..., description="Comma-separated list of symbols"),
    start_date: Optional[str] = Query(None),
    end_date:   Optional[str] = Query(None),
    limit:      int           = Query(252, ge=1, le=2000),
):
    """Return historical OHLCV bars for multiple stocks, keyed by symbol."""
    sym_list = [s.strip().upper() for s in symbols.split(",") if s.strip()]
    if not sym_list:
        raise HTTPException(status_code=400, detail="Provide at least one symbol.")
    if len(sym_list) > 10:
        raise HTTPException(status_code=400, detail="Maximum 10 symbols per comparison history request.")
    result = get_comparison_history(sym_list, start_date, end_date)
    return {
        "symbols": sym_list,
        "data":    result,
    }
