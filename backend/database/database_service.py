"""
database_service.py – Low-level Supabase query helpers.

All functions accept optional pagination parameters (page / page_size) and
return a typed dict so callers can introspect the result without reaching into
raw Supabase response objects.

Tables used:
  stock              – static stock metadata
  stock_price_daily  – OHLCV daily history (composite PK: stock_id + date)
"""

import logging
from datetime import date, datetime
from typing import Any

from database.supabase_client import get_service_client

logger = logging.getLogger(__name__)

# Maximum rows Supabase returns per request by default.
# We stay comfortably below the PostgREST limit (1 000 by default on hosted).
DEFAULT_PAGE_SIZE = 500
MAX_PAGE_SIZE = 1000


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _client():
    """Return the service-role client; raise if unavailable."""
    client = get_service_client()
    if client is None:
        raise RuntimeError("Supabase client is not initialised. Check SUPABASE_URL / SUPABASE_KEY.")
    return client


def _safe_execute(query) -> list[dict]:
    """Execute a Supabase query and return the data list, or [] on error."""
    try:
        response = query.execute()
        return response.data or []
    except Exception as exc:
        logger.error("Supabase query error: %s", exc)
        return []


# ---------------------------------------------------------------------------
# stock table
# ---------------------------------------------------------------------------

def fetch_all_stocks(active_only: bool = True) -> list[dict]:
    """
    Return all rows from the ``stock`` table.

    Args:
        active_only: When True (default), filters to is_active = True.

    Returns:
        List of dicts with keys: stock_id, symbol, company_name, exchange,
        sector, is_active.
    """
    q = _client().table("stock").select(
        "stock_id, symbol, company_name, exchange, sector, is_active"
    )
    if active_only:
        q = q.eq("is_active", True)
    return _safe_execute(q.order("symbol"))


def fetch_stock_by_symbol(symbol: str) -> dict | None:
    """
    Return the metadata row for a single stock symbol.

    Args:
        symbol: e.g. ``"RELIANCE.NS"``

    Returns:
        dict or None if not found.
    """
    rows = _safe_execute(
        _client()
        .table("stock")
        .select("stock_id, symbol, company_name, exchange, sector, is_active")
        .eq("symbol", symbol.upper())
        .limit(1)
    )
    return rows[0] if rows else None


def fetch_stock_by_id(stock_id: int) -> dict | None:
    """Return metadata for a single stock_id."""
    rows = _safe_execute(
        _client()
        .table("stock")
        .select("stock_id, symbol, company_name, exchange, sector, is_active")
        .eq("stock_id", stock_id)
        .limit(1)
    )
    return rows[0] if rows else None


# ---------------------------------------------------------------------------
# stock_price_daily table – single stock
# ---------------------------------------------------------------------------

def fetch_price_history(
    symbol: str,
    start_date: str | None = None,
    end_date: str | None = None,
    page: int = 1,
    page_size: int = DEFAULT_PAGE_SIZE,
) -> dict[str, Any]:
    """
    Fetch paginated daily price history for one stock.

    Args:
        symbol:     Stock symbol (must match the ``stock.symbol`` column).
        start_date: ISO date string ``"YYYY-MM-DD"`` (inclusive).
        end_date:   ISO date string ``"YYYY-MM-DD"`` (inclusive).
        page:       1-based page number.
        page_size:  Rows per page (capped at MAX_PAGE_SIZE).

    Returns:
        {
            "symbol":        str,
            "stock_id":      int,
            "page":          int,
            "page_size":     int,
            "total_records": int,   # grand total matching the current filters
            "page_count":    int,   # rows on this page
            "has_more":      bool,
            "data":          list[dict],
        }
    """
    page_size = min(page_size, MAX_PAGE_SIZE)
    offset = (page - 1) * page_size

    stock = fetch_stock_by_symbol(symbol)
    if not stock:
        return _empty_page(symbol, page, page_size)

    stock_id = stock["stock_id"]

    # -- Grand total (uses count="exact" with same filters, no data transfer) --
    count_q = (
        _client()
        .table("stock_price_daily")
        .select("stock_id", count="exact")
        .eq("stock_id", stock_id)
    )
    if start_date:
        count_q = count_q.gte("date", start_date)
    if end_date:
        count_q = count_q.lte("date", end_date)
    try:
        total_records = count_q.execute().count or 0
    except Exception:
        total_records = -1   # -1 signals "unknown" if count fails

    # -- Data page --
    q = (
        _client()
        .table("stock_price_daily")
        .select(
            "date, open, high, low, close, volume, "
            "dividends, stock_splits, is_holiday_marker, "
            "outlier_flag, daily_return_pct"
        )
        .eq("stock_id", stock_id)
    )

    if start_date:
        q = q.gte("date", start_date)
    if end_date:
        q = q.lte("date", end_date)

    q = q.order("date").range(offset, offset + page_size - 1)
    rows = _safe_execute(q)

    # Enrich each row with the symbol for downstream convenience
    for row in rows:
        row["symbol"] = symbol

    return {
        "symbol":        symbol,
        "stock_id":      stock_id,
        "page":          page,
        "page_size":     page_size,
        "total_records": total_records,
        "page_count":    len(rows),
        "has_more":      len(rows) == page_size,
        "data":          rows,
    }


def fetch_all_price_history(
    symbol: str,
    start_date: str | None = None,
    end_date: str | None = None,
) -> list[dict]:
    """
    Convenience wrapper – fetches ALL pages for a symbol and returns a flat list.
    Use only when you genuinely need the full dataset (e.g. for ML training).
    For dashboard queries prefer the paginated variant.
    """
    all_rows: list[dict] = []
    page = 1
    while True:
        result = fetch_price_history(symbol, start_date, end_date, page=page)
        all_rows.extend(result["data"])
        if not result["has_more"]:
            break
        page += 1
    return all_rows


def fetch_latest_price(symbol: str) -> dict | None:
    """
    Return the most recent daily price record for a stock.

    Returns:
        dict with OHLCV fields, or None if the stock / data is not found.
    """
    stock = fetch_stock_by_symbol(symbol)
    if not stock:
        return None

    rows = _safe_execute(
        _client()
        .table("stock_price_daily")
        .select("date, open, high, low, close, volume, daily_return_pct")
        .eq("stock_id", stock["stock_id"])
        .order("date", desc=True)
        .limit(1)
    )
    if not rows:
        return None
    rows[0]["symbol"] = symbol
    return rows[0]


def fetch_ohlcv(
    symbol: str,
    start_date: str | None = None,
    end_date: str | None = None,
    page: int = 1,
    page_size: int = DEFAULT_PAGE_SIZE,
) -> dict[str, Any]:
    """
    Return only the OHLCV columns (lighter payload than full history).
    Same pagination semantics as :func:`fetch_price_history`.
    """
    page_size = min(page_size, MAX_PAGE_SIZE)
    offset = (page - 1) * page_size

    stock = fetch_stock_by_symbol(symbol)
    if not stock:
        return _empty_page(symbol, page, page_size)

    q = (
        _client()
        .table("stock_price_daily")
        .select("date, open, high, low, close, volume")
        .eq("stock_id", stock["stock_id"])
    )
    if start_date:
        q = q.gte("date", start_date)
    if end_date:
        q = q.lte("date", end_date)

    q = q.order("date").range(offset, offset + page_size - 1)
    rows = _safe_execute(q)
    for row in rows:
        row["symbol"] = symbol

    return {
        "symbol":    symbol,
        "stock_id":  stock["stock_id"],
        "page":      page,
        "page_size": page_size,
        "total":     len(rows),
        "has_more":  len(rows) == page_size,
        "data":      rows,
    }


def fetch_dividends_and_splits(symbol: str) -> list[dict]:
    """
    Return all rows that have a non-zero dividend or stock_split for a stock.
    """
    stock = fetch_stock_by_symbol(symbol)
    if not stock:
        return []

    # Fetch rows where dividends > 0 OR stock_splits > 0
    rows_div = _safe_execute(
        _client()
        .table("stock_price_daily")
        .select("date, dividends, stock_splits")
        .eq("stock_id", stock["stock_id"])
        .gt("dividends", 0)
        .order("date")
    )
    rows_split = _safe_execute(
        _client()
        .table("stock_price_daily")
        .select("date, dividends, stock_splits")
        .eq("stock_id", stock["stock_id"])
        .gt("stock_splits", 0)
        .order("date")
    )

    # Merge and deduplicate by date
    seen: set[str] = set()
    combined: list[dict] = []
    for row in rows_div + rows_split:
        d = row["date"]
        if d not in seen:
            seen.add(d)
            row["symbol"] = symbol
            combined.append(row)

    combined.sort(key=lambda r: r["date"])
    return combined


# ---------------------------------------------------------------------------
# Multi-stock helpers
# ---------------------------------------------------------------------------

def fetch_multiple_stocks_latest(symbols: list[str]) -> list[dict]:
    """
    Return the latest price record for each symbol in ``symbols``.
    Runs queries concurrently where possible (simple sequential fallback).
    """
    results: list[dict] = []
    for sym in symbols:
        row = fetch_latest_price(sym)
        if row:
            results.append(row)
    return results


def fetch_multiple_stocks_history(
    symbols: list[str],
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict[str, list[dict]]:
    """
    Return full price history for multiple symbols in a single dict keyed by symbol.
    Uses sequential page-fetching per symbol to avoid hitting Supabase limits.
    """
    result: dict[str, list[dict]] = {}
    for sym in symbols:
        result[sym] = fetch_all_price_history(sym, start_date, end_date)
    return result


# ---------------------------------------------------------------------------
# Utility
# ---------------------------------------------------------------------------

def _empty_page(symbol: str, page: int, page_size: int) -> dict[str, Any]:
    return {
        "symbol":        symbol,
        "stock_id":      None,
        "page":          page,
        "page_size":     page_size,
        "total_records": 0,
        "page_count":    0,
        "has_more":      False,
        "data":          [],
    }
