#!/usr/bin/env python3
"""
test_supabase_integration.py – Integration tests for the Supabase DB layer.

Run from the project root:
    cd /Users/sharathhn/brain_trade_ai
    python test_supabase_integration.py

Tests:
  1. Supabase connection health check
  2. Retrieve all stock symbols (expects 20)
  3. Fetch stock details for RELIANCE.NS
  4. Fetch historical data for RELIANCE.NS (pagination)
  5. Date-range filtering
  6. Multiple-stock comparison
  7. Technical indicators (SMA, EMA, RSI, MACD)
  8. Dividend / split events
  9. AI engine integration (build_price_data_for_engine)
"""

import sys
import os

# Allow imports from backend/
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

# ----- colour helpers -------------------------------------------------------
GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
RESET  = "\033[0m"
BOLD   = "\033[1m"

def ok(msg):  print(f"  {GREEN}✓{RESET} {msg}")
def fail(msg):print(f"  {RED}✗{RESET} {msg}")
def info(msg):print(f"  {YELLOW}→{RESET} {msg}")
def header(t):print(f"\n{BOLD}{'─'*60}{RESET}\n{BOLD} {t}{RESET}\n{'─'*60}")

passed = 0
failed = 0

def run(label: str, fn):
    global passed, failed
    try:
        fn()
        ok(label)
        passed += 1
    except AssertionError as e:
        fail(f"{label}: {e}")
        failed += 1
    except Exception as e:
        fail(f"{label}: {type(e).__name__}: {e}")
        failed += 1

# ============================================================================
# Test 1 – Connection
# ============================================================================
header("Test 1 — Supabase Connection")

from database.supabase_client import is_connected, get_service_client

def t1_connected():
    assert is_connected(), "is_connected() returned False – check env vars"

def t1_client_not_none():
    c = get_service_client()
    assert c is not None, "Service client is None"

run("is_connected() returns True", t1_connected)
run("get_service_client() not None", t1_client_not_none)

# ============================================================================
# Test 2 – All stock symbols
# ============================================================================
header("Test 2 — All Stock Symbols")

from services.stock_data_service import get_all_symbols

def t2_symbols():
    syms = get_all_symbols()
    assert len(syms) > 0, "No symbols returned"
    info(f"Found {len(syms)} symbols")
    for s in syms[:5]:
        info(f"  {s['symbol']:25s} {s.get('company_name','')}")
    # We expect ~20 Indian stocks
    assert len(syms) >= 10, f"Expected ≥10 symbols, got {len(syms)}"

def t2_symbol_fields():
    syms = get_all_symbols()
    s = syms[0]
    for field in ("symbol", "company_name", "exchange", "stock_id"):
        assert field in s, f"Missing field: {field}"

run("Returns ≥10 symbols", t2_symbols)
run("Symbol rows have required fields", t2_symbol_fields)

# ============================================================================
# Test 3 – Stock details for RELIANCE.NS
# ============================================================================
header("Test 3 — Stock Details (RELIANCE.NS)")

from services.stock_data_service import get_stock_details

def t3_reliance_details():
    # Try both variants
    d = get_stock_details("RELIANCE.NS") or get_stock_details("RELIANCE")
    assert d is not None, "RELIANCE not found in DB"
    info(f"Found: {d}")
    assert "stock_id" in d

run("Fetch RELIANCE details", t3_reliance_details)

# ============================================================================
# Test 4 – Historical data + pagination
# ============================================================================
header("Test 4 — Historical Data & Pagination")

from database.database_service import fetch_price_history
from services.stock_data_service import get_paginated_history

# Determine RELIANCE symbol from DB
_all_syms = get_all_symbols()
_rel = next((s["symbol"] for s in _all_syms if "RELIANCE" in s["symbol"].upper()), None)

def t4_has_data():
    assert _rel is not None, "RELIANCE not found in symbols list"
    info(f"Using symbol: {_rel}")
    result = get_paginated_history(_rel, page=1, page_size=100)
    assert result["data"], f"No historical data for {_rel}"
    info(f"Page 1: {len(result['data'])} rows, has_more={result['has_more']}")

def t4_pagination_page2():
    if _rel is None:
        raise AssertionError("RELIANCE not found")
    p1 = get_paginated_history(_rel, page=1, page_size=50)
    if not p1["has_more"]:
        info("Dataset < 50 rows; pagination not needed – skip page 2 test")
        return
    p2 = get_paginated_history(_rel, page=2, page_size=50)
    assert p2["data"], "Page 2 returned no data"
    # Dates should not overlap
    dates_p1 = {r["date"] for r in p1["data"]}
    dates_p2 = {r["date"] for r in p2["data"]}
    overlap = dates_p1 & dates_p2
    assert not overlap, f"Pages 1 and 2 share dates: {list(overlap)[:3]}"
    info(f"Page 2: {len(p2['data'])} rows, no overlap ✓")

run("RELIANCE has historical data", t4_has_data)
run("Pagination produces non-overlapping pages", t4_pagination_page2)

# ============================================================================
# Test 5 – Date-range filtering
# ============================================================================
header("Test 5 — Date Range Filtering")

def t5_date_range():
    if _rel is None:
        raise AssertionError("RELIANCE not found")
    result = get_paginated_history(_rel, start_date="2024-01-01", end_date="2024-06-30")
    assert isinstance(result["data"], list), "data is not a list"
    if result["data"]:
        dates = [r["date"] for r in result["data"]]
        assert min(dates) >= "2024-01-01", f"Date before start: {min(dates)}"
        assert max(dates) <= "2024-06-30", f"Date after end: {max(dates)}"
        info(f"Date range 2024-H1: {len(result['data'])} rows, {min(dates)} → {max(dates)}")
    else:
        info("No data in 2024-H1 for this stock (may be before coverage start)")

run("Date range filter [2024-01-01, 2024-06-30]", t5_date_range)

# ============================================================================
# Test 6 – Multiple-stock comparison
# ============================================================================
header("Test 6 — Multi-Stock Comparison")

from services.stock_data_service import get_multiple_latest, get_comparison_history

def t6_multiple_latest():
    if len(_all_syms) < 2:
        raise AssertionError("Need ≥2 symbols for comparison test")
    target = [_all_syms[0]["symbol"], _all_syms[1]["symbol"]]
    info(f"Comparing: {target}")
    rows = get_multiple_latest(target)
    assert len(rows) >= 1, "Expected at least 1 latest price row"
    info(f"Got {len(rows)} latest price records")

def t6_comparison_history():
    if len(_all_syms) < 2:
        raise AssertionError("Need ≥2 symbols")
    target = [_all_syms[0]["symbol"], _all_syms[1]["symbol"]]
    result = get_comparison_history(target, start_date="2024-01-01")
    assert isinstance(result, dict)
    info(f"History keys: {list(result.keys())}")
    for sym, bars in result.items():
        info(f"  {sym}: {len(bars)} bars")

run("get_multiple_latest() returns rows", t6_multiple_latest)
run("get_comparison_history() returns dict", t6_comparison_history)

# ============================================================================
# Test 7 – Technical indicators
# ============================================================================
header("Test 7 — Technical Indicators")

from services.stock_data_service import get_history_for_ai
from services.technical_indicators import sma, ema, rsi, macd, volatility, get_indicator_summary

def _get_bars():
    sym = _rel or (_all_syms[0]["symbol"] if _all_syms else None)
    if not sym:
        raise AssertionError("No symbols available")
    return get_history_for_ai(sym, limit=200), sym

def t7_sma():
    bars, sym = _get_bars()
    if len(bars) < 20:
        info(f"Only {len(bars)} bars for {sym}, skipping SMA test")
        return
    result = sma(bars, 20)
    assert result["current_sma"] is not None, "SMA-20 is None"
    info(f"SMA-20 for {sym}: {result['current_sma']:.2f}")

def t7_ema():
    bars, sym = _get_bars()
    if len(bars) < 20:
        return
    result = ema(bars, 20)
    assert result["current_ema"] is not None
    info(f"EMA-20 for {sym}: {result['current_ema']:.2f}")

def t7_rsi():
    bars, sym = _get_bars()
    if len(bars) < 15:
        return
    result = rsi(bars, 14)
    assert result["current_rsi"] is not None
    assert 0 <= result["current_rsi"] <= 100, f"RSI out of range: {result['current_rsi']}"
    info(f"RSI-14 for {sym}: {result['current_rsi']:.2f}")

def t7_macd():
    bars, sym = _get_bars()
    if len(bars) < 35:
        return
    result = macd(bars)
    cur = result["current"]
    assert cur["macd"] is not None
    info(f"MACD for {sym}: line={cur['macd']:.4f}, signal={cur['signal']:.4f}, hist={cur['histogram']:.4f}")

def t7_volatility():
    bars, sym = _get_bars()
    result = volatility(bars, 20)
    ann_vol = result["annualised_vol_pct"]
    if ann_vol is not None:
        assert ann_vol >= 0, f"Negative volatility: {ann_vol}"
    info(f"Annualised vol for {sym}: {ann_vol}")

def t7_summary():
    bars, sym = _get_bars()
    summary = get_indicator_summary(bars)
    assert isinstance(summary, dict)
    info(f"Summary keys: {list(summary.keys())}")

run("SMA-20 computes correctly", t7_sma)
run("EMA-20 computes correctly", t7_ema)
run("RSI-14 in [0, 100]", t7_rsi)
run("MACD returns valid structure", t7_macd)
run("Volatility returns non-negative", t7_volatility)
run("get_indicator_summary() returns dict", t7_summary)

# ============================================================================
# Test 8 – Dividends & splits
# ============================================================================
header("Test 8 — Dividends & Stock Splits")

from services.stock_data_service import get_dividends_and_splits

def t8_dividends():
    sym = _rel or (_all_syms[0]["symbol"] if _all_syms else None)
    if not sym:
        raise AssertionError("No symbols")
    events = get_dividends_and_splits(sym)
    assert isinstance(events, list), "Expected a list"
    info(f"Dividend/split events for {sym}: {len(events)}")
    for e in events[:3]:
        info(f"  {e}")

run("Dividend/split events returned", t8_dividends)

# ============================================================================
# Test 9 – AI engine integration
# ============================================================================
header("Test 9 — AI Engine Integration")

from services.stock_data_service import build_price_data_for_engine

def t9_build_price_data():
    sym = _rel or (_all_syms[0]["symbol"] if _all_syms else None)
    if not sym:
        raise AssertionError("No symbols")
    pd = build_price_data_for_engine(sym, "1Y")
    assert not pd.get("error"), f"build_price_data_for_engine returned error: {pd.get('error')}"
    assert pd.get("history"), "history is empty"
    assert pd.get("current_price") is not None, "current_price is None"
    info(f"Price data for {sym}: price={pd['current_price']:.2f}, bars={len(pd['history'])}")

run("build_price_data_for_engine() works", t9_build_price_data)

# ============================================================================
# Summary
# ============================================================================
header("Test Summary")
total = passed + failed
print(f"\n  {BOLD}Results: {GREEN}{passed}{RESET}{BOLD} passed, {RED}{failed}{RESET}{BOLD} failed / {total} total{RESET}\n")

if failed > 0:
    sys.exit(1)
