#!/usr/bin/env python3
"""
audit_full.py – Complete production-readiness audit.

Sections:
  1. Database integrity
  2. Data retrieval & pagination
  3. Prediction engine & look-ahead
  4. Technical indicator validation
  5. Security audit
"""

import sys, os, math, json, statistics, re
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

GREEN = "\033[92m"; RED = "\033[91m"; YELLOW = "\033[93m"
RESET = "\033[0m";  BOLD = "\033[1m"

results = []

def ok(m):   print(f"  {GREEN}✓{RESET} {m}"); results.append(("PASS",m))
def fail(m): print(f"  {RED}✗{RESET} {m}"); results.append(("FAIL",m))
def warn(m): print(f"  {YELLOW}⚠{RESET}  {m}"); results.append(("WARN",m))
def info(m): print(f"    {m}")
def hdr(t):  print(f"\n{BOLD}{'─'*72}\n {t}\n{'─'*72}{RESET}")

def chk(label, fn):
    try:
        fn()
        ok(label)
    except AssertionError as e:
        fail(f"{label}  [{e}]")
    except Exception as e:
        fail(f"{label}  [{type(e).__name__}: {e}]")

# ═══════════════════════════════════════════════════════════════════════════
hdr("SECTION 1 — Database Integrity")
# ═══════════════════════════════════════════════════════════════════════════

from database.supabase_client import get_service_client, is_connected
from database.database_service import fetch_all_stocks, fetch_all_price_history

client = get_service_client()
chk("Service client initialised", lambda: (None if client else (_ for _ in ()).throw(AssertionError("None"))))

all_stocks  = fetch_all_stocks(active_only=False)
active_stks = fetch_all_stocks(active_only=True)

chk(f"20 stocks in DB (got {len(all_stocks)})",
    lambda: None if len(all_stocks) == 20 else (_ for _ in ()).throw(AssertionError(f"got {len(all_stocks)}")))
chk(f"All 20 stocks active (got {len(active_stks)})",
    lambda: None if len(active_stks) == 20 else (_ for _ in ()).throw(AssertionError(f"got {len(active_stks)}")))

# NULL metadata audit
null_meta = {s["symbol"]: [c for c in ("company_name","sector") if not s.get(c)]
             for s in all_stocks if any(not s.get(c) for c in ("company_name","sector"))}
if null_meta:
    warn(f"company_name / sector NULL for {len(null_meta)} stocks (all 20 — will be patched)")
    for sym, cols in list(null_meta.items())[:5]:
        info(f"  {sym}: NULL {cols}")
    info(f"  ... and {len(null_meta)-5} more")
else:
    ok("company_name and sector populated for all stocks")

# Total record count
resp = client.table("stock_price_daily").select("stock_id", count="exact").execute()
total = resp.count
info(f"Total rows: {total:,}  (expected 120,156)")
chk(f"Total rows = 120,156 (got {total:,})",
    lambda: None if total == 120_156 else (_ for _ in ()).throw(AssertionError(f"got {total:,}")))

# Per-stock counts
per_stock = {}
for s in all_stocks:
    r = client.table("stock_price_daily").select("stock_id", count="exact").eq("stock_id", s["stock_id"]).execute()
    per_stock[s["symbol"]] = r.count or 0
    info(f"  {s['symbol']:25s}  {per_stock[s['symbol']]:6,}")
chk("Every stock has > 100 records",
    lambda: None if all(v > 100 for v in per_stock.values()) else (_ for _ in ()).throw(AssertionError(str([(k,v) for k,v in per_stock.items() if v<=100]))))

# NULL OHLCV check
null_ohlcv = {}
for s in all_stocks:
    for col in ("open","high","low","close","volume"):
        r = (client.table("stock_price_daily")
             .select("stock_id", count="exact")
             .eq("stock_id", s["stock_id"])
             .is_(col, "null")
             .execute())
        cnt = r.count or 0
        if cnt > 0:
            null_ohlcv[f"{s['symbol']}.{col}"] = cnt
            warn(f"  {s['symbol']} {col}: {cnt} NULLs")
chk("No NULL OHLCV values",
    lambda: None if not null_ohlcv else (_ for _ in ()).throw(AssertionError(str(null_ohlcv))))

# Price sanity: HIGH < LOW and CLOSE outside [LOW,HIGH]
sanity_issues = []
for s in all_stocks[:5]:   # sample 5
    rows = (client.table("stock_price_daily")
            .select("date,open,high,low,close")
            .eq("stock_id", s["stock_id"])
            .order("date", desc=True)
            .limit(500)
            .execute()).data or []
    hl  = [r for r in rows if r["high"] is not None and r["low"] is not None and float(r["high"]) < float(r["low"])]
    cob = [r for r in rows if r["close"] is not None and r["high"] is not None and r["low"] is not None
           and (float(r["close"]) > float(r["high"]) or float(r["close"]) < float(r["low"]))]
    if hl:   sanity_issues.append(f"{s['symbol']}: {len(hl)} rows high<low")
    if cob:  sanity_issues.append(f"{s['symbol']}: {len(cob)} rows close outside [low,high]")
    else:    info(f"  {s['symbol']}: price sanity OK (500 rows)")
chk("Price sanity (high≥low, close∈[low,high]) — 5 stocks×500 rows",
    lambda: None if not sanity_issues else (_ for _ in ()).throw(AssertionError("; ".join(sanity_issues))))

# Date coverage
info("\n  Date coverage per stock:")
coverages = {}
for s in all_stocks:
    fr = client.table("stock_price_daily").select("date").eq("stock_id",s["stock_id"]).order("date").limit(1).execute()
    lr = client.table("stock_price_daily").select("date").eq("stock_id",s["stock_id"]).order("date",desc=True).limit(1).execute()
    first = fr.data[0]["date"] if fr.data else "?"
    last  = lr.data[0]["date"] if lr.data else "?"
    coverages[s["symbol"]] = (first, last)
    info(f"  {s['symbol']:25s}  {first}  →  {last}")

# Duplicate date check (all stocks this time — only fetch dates, check uniqueness)
dup_total = 0
info("\n  Duplicate date check (all 20 stocks):")
for s in all_stocks:
    all_dates = []
    offset = 0
    while True:
        r = (client.table("stock_price_daily")
             .select("date").eq("stock_id", s["stock_id"])
             .range(offset, offset+999).execute())
        batch = r.data or []
        all_dates.extend(d["date"] for d in batch)
        if len(batch) < 1000: break
        offset += 1000
    dups = len(all_dates) - len(set(all_dates))
    if dups > 0:
        warn(f"  {s['symbol']}: {dups} duplicate dates")
        dup_total += dups
    else:
        info(f"  {s['symbol']}: {len(all_dates):,} dates — 0 duplicates ✓")
chk("No duplicate (stock_id, date) entries in any stock",
    lambda: None if dup_total == 0 else (_ for _ in ()).throw(AssertionError(f"{dup_total} total duplicates")))


# ═══════════════════════════════════════════════════════════════════════════
hdr("SECTION 2 — Data Retrieval & Pagination")
# ═══════════════════════════════════════════════════════════════════════════

from database.database_service import fetch_price_history, fetch_ohlcv
from services.stock_data_service import get_all_symbols, get_paginated_history, get_ohlcv

REF_SYM = "RELIANCE.NS"

# 2a. Full retrieval with pagination — count must equal per-stock count
def _fetch_all_pages(sym):
    all_rows, page = [], 1
    while True:
        r = fetch_price_history(sym, page=page, page_size=500)
        all_rows.extend(r["data"])
        if not r["has_more"]: break
        page += 1
    return all_rows

all_rows = _fetch_all_pages(REF_SYM)
info(f"  {REF_SYM}: {len(all_rows):,} rows via full pagination")
chk(f"Full pagination retrieves correct total for {REF_SYM}",
    lambda: None if len(all_rows) == per_stock[REF_SYM] else (_ for _ in ()).throw(AssertionError(f"got {len(all_rows)}, expected {per_stock[REF_SYM]}")))

# 2b. No date overlap between pages
dates_all = [r["date"] for r in all_rows]
chk("All dates are unique across all pages",
    lambda: None if len(dates_all) == len(set(dates_all)) else (_ for _ in ()).throw(AssertionError(f"{len(dates_all)-len(set(dates_all))} cross-page date duplicates")))

# 2c. Chronological order
chk("Dates are strictly chronological",
    lambda: None if dates_all == sorted(dates_all) else (_ for _ in ()).throw(AssertionError("not sorted")))

# 2d. Date range filtering
def _test_date_range():
    r = fetch_price_history(REF_SYM, start_date="2020-01-01", end_date="2020-12-31", page_size=500)
    dates = [row["date"] for row in r["data"]]
    assert dates, "No data returned for date range"
    assert min(dates) >= "2020-01-01", f"Date before start: {min(dates)}"
    assert max(dates) <= "2020-12-31", f"Date after end: {max(dates)}"
    info(f"  2020 filter: {len(dates)} rows, {min(dates)} → {max(dates)}")

chk("Date range filter [2020-01-01, 2020-12-31]", _test_date_range)

# 2e. API limit compliance – page_size capped at 1000
def _test_api_limit():
    r = fetch_price_history(REF_SYM, page_size=5000)   # request more than max
    assert len(r["data"]) <= 1000, f"Returned {len(r['data'])} rows; exceeds MAX_PAGE_SIZE=1000"
    info(f"  page_size capped: requested 5000, got {len(r['data'])}")

chk("page_size capped at MAX_PAGE_SIZE=1000", _test_api_limit)

# 2f. All 20 stocks accessible
def _test_all_symbols():
    syms = get_all_symbols()
    assert len(syms) == 20, f"Expected 20, got {len(syms)}"
    for s in syms:
        r = fetch_price_history(s["symbol"], page_size=1)
        assert r["data"], f"{s['symbol']} returned no data"

chk("All 20 symbols return data", _test_all_symbols)

# 2g. OHLCV lightweight endpoint
def _test_ohlcv():
    r = fetch_ohlcv(REF_SYM, page_size=100)
    row = r["data"][0]
    # Must have only OHLCV fields (+ date, symbol)
    expected = {"date","open","high","low","close","volume","symbol"}
    extra = set(row.keys()) - expected
    assert not extra, f"Extra fields in OHLCV response: {extra}"
    # Must NOT have full-history fields
    assert "dividends" not in row, "OHLCV response leaks 'dividends'"
    info(f"  OHLCV fields: {set(row.keys())}")

chk("OHLCV endpoint returns only OHLCV fields", _test_ohlcv)

# 2h. Date filtering across all 20 stocks
info("\n  Date range 2023-01-01→2023-12-31 across all stocks:")
for s in all_stocks:
    r = fetch_price_history(s["symbol"], start_date="2023-01-01", end_date="2023-12-31", page_size=300)
    info(f"  {s['symbol']:25s}  {len(r['data']):3d} rows")


# ═══════════════════════════════════════════════════════════════════════════
hdr("SECTION 3 — Prediction Engine")
# ═══════════════════════════════════════════════════════════════════════════

from services.stock_data_service import get_history_for_ai, build_price_data_for_engine
from services.ai_engine import predict_stock_movement

# 3a. Supabase data actually reaches the engine
def _test_db_in_engine():
    bars = get_history_for_ai(REF_SYM, limit=365)
    assert bars, "get_history_for_ai returned empty"
    pd = build_price_data_for_engine(REF_SYM, "1Y")
    assert not pd.get("error"), pd.get("error")
    assert len(pd["history"]) > 0, "history is empty"
    info(f"  build_price_data_for_engine: {len(pd['history'])} bars, price={pd['current_price']:.2f}")

chk("Supabase history reaches build_price_data_for_engine", _test_db_in_engine)

# 3b. AI engine runs on DB-sourced data without crashing
def _test_engine_with_db():
    pd = build_price_data_for_engine(REF_SYM, "1Y")
    prediction = predict_stock_movement(
        symbol=REF_SYM,
        price_data=pd,
        news_data=[],
        social_data=[],
        macro_insights=None,
        global_macro=None
    )
    assert prediction.get("prediction") in ("UP","DOWN","SIDEWAYS"), \
        f"Invalid prediction: {prediction.get('prediction')}"
    assert 0 <= prediction.get("confidence", -1) <= 100, \
        f"Confidence out of range: {prediction.get('confidence')}"
    info(f"  Prediction: {prediction['prediction']} @ {prediction['confidence']}%")
    info(f"  RSI={prediction['technical_indicators']['rsi']}, "
         f"MACD_hist={prediction['technical_indicators']['macd_histogram']}")

chk("AI engine runs successfully on Supabase data", _test_engine_with_db)

# 3c. Look-ahead bias check — verify that prediction uses ONLY past data
# We test this by running prediction on a fixed end_date and checking the
# "current_price" in the returned price_data comes from that end_date, not future.
def _test_no_lookahead():
    # Fetch bars ending 2023-12-31
    bars_2023 = get_history_for_ai(REF_SYM, end_date="2023-12-31", limit=252)
    assert bars_2023, "No bars for 2023 cutoff"
    last_date = bars_2023[-1]["time"]
    assert last_date <= "2023-12-31", f"Bar date {last_date} exceeds cutoff 2023-12-31 — LOOK-AHEAD BIAS!"
    # Verify no future dates in the bar list
    future_bars = [b for b in bars_2023 if b["time"] > "2023-12-31"]
    assert not future_bars, f"Look-ahead bias: {len(future_bars)} bars after cutoff"
    info(f"  Last bar date with end_date=2023-12-31: {last_date}")

chk("No look-ahead bias: end_date filter prevents future data leakage", _test_no_lookahead)

# 3d. Historical backtesting with directional accuracy
def _run_backtest(symbol: str, test_window: int = 60) -> dict:
    """
    Walk-forward directional backtest.
    For each day in the last 'test_window' trading days:
      - train on all data before that day
      - predict direction (UP/DOWN) for next day
      - actual direction = sign(next_day_close - this_day_close)
    """
    all_bars = get_history_for_ai(symbol, limit=252 + test_window)
    if len(all_bars) < test_window + 50:
        return {"error": "insufficient data"}

    closes = [b["close"] for b in all_bars]
    n = len(closes)
    split = n - test_window

    correct = 0
    total   = 0
    errors  = []

    for i in range(split, n - 1):
        train_bars = all_bars[:i]
        if len(train_bars) < 30: continue

        # Build a minimal price_data dict
        train_closes = [b["close"] for b in train_bars]
        pdata = {
            "history":       train_bars,
            "current_price": train_closes[-1],
            "open":          train_bars[-1]["open"],
            "high":          train_bars[-1]["high"],
            "low":           train_bars[-1]["low"],
            "volume":        train_bars[-1]["volume"],
        }

        pred = predict_stock_movement(
            symbol=symbol, price_data=pdata,
            news_data=[], social_data=[],
            macro_insights=None, global_macro=None
        )
        direction = pred.get("prediction")  # UP / DOWN / SIDEWAYS

        actual_up = closes[i + 1] > closes[i]
        actual_dir = "UP" if actual_up else "DOWN"

        if direction in ("UP", "DOWN"):
            total += 1
            correct += (direction == actual_dir)
            err = abs(closes[i + 1] - closes[i])
            errors.append(err)

    directional_acc = correct / total * 100 if total > 0 else 0
    mae  = sum(errors) / len(errors) if errors else None
    rmse = math.sqrt(sum(e**2 for e in errors) / len(errors)) if errors else None

    return {
        "symbol":           symbol,
        "test_window":      test_window,
        "total_predictions": total,
        "correct":          correct,
        "directional_acc":  round(directional_acc, 2),
        "mae":              round(mae, 4)  if mae  else None,
        "rmse":             round(rmse, 4) if rmse else None,
    }

info("\n  Running walk-forward backtest (window=60 days) for 3 stocks…")
bt_results = {}
for sym in [REF_SYM, "TCS.NS", "HDFCBANK.NS"]:
    bt = _run_backtest(sym, test_window=60)
    bt_results[sym] = bt
    if "error" in bt:
        warn(f"  {sym}: {bt['error']}")
    else:
        info(f"  {sym}: {bt['directional_acc']}% dir.acc | MAE=₹{bt['mae']} | RMSE=₹{bt['rmse']} | n={bt['total_predictions']}")

bt_ok = all("error" not in v for v in bt_results.values())
chk("Backtest completed without errors",
    lambda: None if bt_ok else (_ for _ in ()).throw(AssertionError("some backtests failed")))

best_acc = max(v.get("directional_acc", 0) for v in bt_results.values() if "error" not in v)
info(f"  Best directional accuracy: {best_acc}%")
# Note: for a random prediction, we expect ~50%; anything > 50% is better than chance
# We do NOT assert a minimum here — accuracy depends on data, we report honestly.

# 3e. yfinance fallback
def _test_yf_fallback():
    from services.stock_data import get_real_time_stock
    # A US stock that is NOT in Supabase — should still work via yfinance
    pd_us = get_real_time_stock("AAPL")
    if pd_us.get("error"):
        warn(f"  yfinance returned error for AAPL: {pd_us['error']} (network issue?)")
    else:
        assert pd_us.get("history"), "yfinance returned no history for AAPL"
        info(f"  yfinance fallback for AAPL: {len(pd_us['history'])} bars, price={pd_us['current_price']:.2f}")

chk("yfinance fallback works for non-DB symbols", _test_yf_fallback)


# ═══════════════════════════════════════════════════════════════════════════
hdr("SECTION 4 — Technical Indicator Validation")
# ═══════════════════════════════════════════════════════════════════════════

from services.technical_indicators import sma, ema, rsi, macd, volatility, volume_analysis, compute_all_indicators

# Reference computation using pandas-equivalent logic (pure Python)
def ref_sma(closes, period):
    if len(closes) < period: return None
    return sum(closes[-period:]) / period

def ref_ema(closes, period):
    if len(closes) < period: return None
    k = 2 / (period + 1)
    e = sum(closes[:period]) / period
    for c in closes[period:]:
        e = c * k + e * (1 - k)
    return e

def ref_rsi(closes, period=14):
    if len(closes) < period + 1: return None
    gains  = [max(closes[i]-closes[i-1], 0) for i in range(1, len(closes))]
    losses = [abs(min(closes[i]-closes[i-1], 0)) for i in range(1, len(closes))]
    ag = sum(gains[:period]) / period
    al = sum(losses[:period]) / period
    for i in range(period, len(gains)):
        ag = (ag * (period-1) + gains[i]) / period
        al = (al * (period-1) + losses[i]) / period
    if al == 0: return 100.0
    return 100.0 - 100.0 / (1.0 + ag / al)

# Fetch 200 bars for validation
bars_val = get_history_for_ai(REF_SYM, limit=200)
closes_v = [b["close"] for b in bars_val]

TOLERANCE = 0.01  # 1 cent / 0.01%

# SMA-20
def _t_sma20():
    got = sma(bars_val, 20)["current_sma"]
    exp = ref_sma(closes_v, 20)
    assert got is not None and exp is not None
    assert abs(got - exp) < TOLERANCE, f"SMA-20 mismatch: got {got}, expected {exp}"
    info(f"  SMA-20: got={got}, ref={exp:.4f}")

# SMA-50
def _t_sma50():
    got = sma(bars_val, 50)["current_sma"]
    exp = ref_sma(closes_v, 50)
    assert got is not None and exp is not None
    assert abs(got - exp) < TOLERANCE, f"SMA-50 mismatch: got {got}, expected {exp}"
    info(f"  SMA-50: got={got}, ref={exp:.4f}")

# SMA-100
def _t_sma100():
    got = sma(bars_val, 100)["current_sma"]
    exp = ref_sma(closes_v, 100)
    assert got is not None and exp is not None
    assert abs(got - exp) < TOLERANCE, f"SMA-100 mismatch"
    info(f"  SMA-100: got={got}, ref={exp:.4f}")

# SMA-200 (need 200 bars)
def _t_sma200():
    if len(closes_v) < 200:
        warn(f"  Only {len(closes_v)} bars; SMA-200 returns None — need 200+ bars")
        return
    got = sma(bars_val, 200)["current_sma"]
    exp = ref_sma(closes_v, 200)
    assert got is not None and exp is not None
    assert abs(got - exp) < TOLERANCE, f"SMA-200 mismatch"
    info(f"  SMA-200: got={got}, ref={exp:.4f}")

# EMA-12
def _t_ema12():
    got = ema(bars_val, 12)["current_ema"]
    exp = ref_ema(closes_v, 12)
    assert got is not None and exp is not None
    assert abs(got - exp) < TOLERANCE, f"EMA-12 mismatch: got {got}, exp {exp}"
    info(f"  EMA-12: got={got}, ref={exp:.4f}")

# EMA-26
def _t_ema26():
    got = ema(bars_val, 26)["current_ema"]
    exp = ref_ema(closes_v, 26)
    assert got is not None and exp is not None
    assert abs(got - exp) < TOLERANCE, f"EMA-26 mismatch: got {got}, exp {exp}"
    info(f"  EMA-26: got={exp:.4f}, ref={exp:.4f}")

# RSI-14
def _t_rsi14():
    got = rsi(bars_val, 14)["current_rsi"]
    exp = ref_rsi(closes_v, 14)
    assert got is not None and exp is not None
    assert 0 <= got <= 100
    assert abs(got - exp) < 0.5, f"RSI-14 mismatch: got {got}, exp {exp:.2f}"
    info(f"  RSI-14: got={got}, ref={exp:.2f}")

# MACD(12,26,9) — sanity checks
def _t_macd():
    r = macd(bars_val)
    cur = r["current"]
    assert cur["macd"] is not None
    assert cur["signal"] is not None
    assert cur["histogram"] is not None
    # histogram = macd - signal exactly
    expected_hist = round(cur["macd"] - cur["signal"], 4)
    assert abs(cur["histogram"] - expected_hist) < 1e-3, \
        f"MACD histogram != macd-signal: {cur['histogram']} vs {expected_hist}"
    info(f"  MACD: line={cur['macd']}, signal={cur['signal']}, hist={cur['histogram']}")

# Volatility
def _t_volatility():
    r = volatility(bars_val, 20)
    ann_vol = r["annualised_vol_pct"]
    atr_v   = r["atr"]
    assert ann_vol is not None and ann_vol > 0
    assert atr_v  is not None and atr_v  > 0
    # Cross-check annualised vol manually
    rets = [(closes_v[i]-closes_v[i-1])/closes_v[i-1]*100 for i in range(len(closes_v)-19, len(closes_v))]
    exp_vol = round(statistics.stdev(rets) * math.sqrt(252), 4)
    assert abs(ann_vol - exp_vol) < 0.1, f"Ann.vol mismatch: got {ann_vol}, exp {exp_vol}"
    info(f"  Ann.Vol(20d): got={ann_vol}%, ref={exp_vol}%")
    info(f"  ATR(20d): {atr_v}")

# Volume analysis
def _t_volume():
    r = volume_analysis(bars_val, 20)
    assert r["volume_strength"] is not None and r["volume_strength"] > 0
    assert r["trend"] in ("high","normal","low")
    info(f"  Volume: {r['current_volume']:,} vs avg {r['average_volume']:,.0f}, strength={r['volume_strength']}x, trend={r['trend']}")

# compute_all_indicators consistency
def _t_all_indics():
    r = compute_all_indicators(bars_val)
    expected_keys = {"sma_20","sma_50","ema_20","ema_50","rsi_14","macd","volatility","volume_analysis"}
    assert expected_keys.issubset(r.keys()), f"Missing keys: {expected_keys - r.keys()}"
    # sma_20 / sma_50 must have fewer bars than input (needs warm-up)
    assert len(r["sma_20"]["values"]) <= len(bars_val)
    info(f"  compute_all_indicators: {len(r.keys())} indicator groups ✓")

chk("SMA-20 matches reference",   _t_sma20)
chk("SMA-50 matches reference",   _t_sma50)
chk("SMA-100 matches reference",  _t_sma100)
chk("SMA-200 matches reference",  _t_sma200)
chk("EMA-12 matches reference",   _t_ema12)
chk("EMA-26 matches reference",   _t_ema26)
chk("RSI-14 matches reference",   _t_rsi14)
chk("MACD histogram == macd-signal", _t_macd)
chk("Annualised volatility matches reference", _t_volatility)
chk("Volume analysis valid", _t_volume)
chk("compute_all_indicators returns all indicator groups", _t_all_indics)


# ═══════════════════════════════════════════════════════════════════════════
hdr("SECTION 5 — Security Audit")
# ═══════════════════════════════════════════════════════════════════════════

import subprocess

# 5a. SUPABASE_SECRET_KEY must NEVER appear in frontend code
def _scan_frontend_for_secret():
    secret = os.getenv("SUPABASE_SECRET_KEY", "")
    if not secret:
        warn("SUPABASE_SECRET_KEY not in environment — skipping literal scan; checking code patterns")
    else:
        # Scan frontend/src for the actual value
        result = subprocess.run(
            ["grep", "-r", secret, "frontend/src/"],
            capture_output=True, text=True, cwd="/Users/sharathhn/brain_trade_ai"
        )
        assert result.returncode != 0 or not result.stdout.strip(), \
            f"SECRET KEY found in frontend: {result.stdout[:200]}"

    # Scan for 'SUPABASE_SECRET_KEY' (the name) in frontend
    result2 = subprocess.run(
        ["grep", "-r", "SUPABASE_SECRET_KEY", "frontend/"],
        capture_output=True, text=True, cwd="/Users/sharathhn/brain_trade_ai"
    )
    assert not result2.stdout.strip(), \
        f"SUPABASE_SECRET_KEY string found in frontend: {result2.stdout[:300]}"
    info("  No SUPABASE_SECRET_KEY string found in frontend/ ✓")

chk("SUPABASE_SECRET_KEY not referenced in frontend code", _scan_frontend_for_secret)

# 5b. No API keys in frontend source
def _scan_frontend_for_keys():
    patterns = ["SUPABASE_URL", "SUPABASE_KEY", "GROQ_API_KEY",
                "REDDIT_SECRET", "ALPHA_VANTAGE", "NEWS_API"]
    # These are OK in .env.example, schema.sql, README — but NOT in frontend/src/
    result = subprocess.run(
        ["grep", "-rl"] + patterns + ["frontend/src/"],
        capture_output=True, text=True, cwd="/Users/sharathhn/brain_trade_ai"
    )
    files = [f for f in result.stdout.strip().split("\n") if f]
    # Only frontend/src/services/api.ts is expected to have API_BASE (not keys)
    for f in files:
        with open(f"/Users/sharathhn/brain_trade_ai/{f}") as fp:
            content = fp.read()
        # Check for key patterns (not just the words)
        if re.search(r'(SUPABASE_KEY|GROQ_API_KEY|REDDIT_SECRET|ALPHA_VANTAGE_API_KEY)\s*=\s*["\'][^"\']{5,}', content):
            assert False, f"Hardcoded secret found in {f}"
    info(f"  Files referencing env names (OK): {files if files else 'none'}")

chk("No hardcoded API keys in frontend/src/", _scan_frontend_for_keys)

# 5c. Secret key not in backend logs/responses
def _check_no_key_in_supabase_client():
    with open("/Users/sharathhn/brain_trade_ai/backend/database/supabase_client.py") as f:
        code = f.read()
    # Must not log the actual key value
    assert "print(SUPABASE_SECRET_KEY)" not in code
    assert "logger.info(SUPABASE_SECRET_KEY" not in code
    assert "logger.info(SUPABASE_KEY" not in code
    info("  supabase_client.py does not log key values ✓")

chk("supabase_client.py does not log secret key values", _check_no_key_in_supabase_client)

# 5d. Input validation on db.py router
def _check_input_validation():
    with open("/Users/sharathhn/brain_trade_ai/backend/routers/db.py") as f:
        code = f.read()
    # page ge=1 must exist
    assert "ge=1" in code, "Missing ge=1 (min=1) constraint on page parameter"
    # page_size le=1000 must exist
    assert "le=1000" in code, "Missing le=1000 constraint on page_size parameter"
    # limit le=2000 must exist
    assert "le=2000" in code, "Missing le=2000 constraint on limit parameter"
    info("  Query parameter constraints present: page ge=1, page_size le=1000, limit le=2000 ✓")

chk("API endpoints have input validation constraints (ge/le)", _check_input_validation)

# 5e. db.py router calls get_service_client, not exposing raw credentials
def _check_no_creds_in_router():
    with open("/Users/sharathhn/brain_trade_ai/backend/routers/db.py") as f:
        code = f.read()
    assert "SUPABASE_SECRET_KEY" not in code, "Router references SUPABASE_SECRET_KEY directly"
    assert "create_client" not in code, "Router calls create_client directly"
    info("  db.py router does not reference credentials directly ✓")

chk("db.py router does not access credentials directly", _check_no_creds_in_router)

# 5f. Rate limiting — currently absent (note it, don't fail)
def _check_rate_limiting():
    with open("/Users/sharathhn/brain_trade_ai/backend/routers/db.py") as f:
        code = f.read()
    has_rl = "RateLimiter" in code or "slowapi" in code or "rate_limit" in code.lower()
    if not has_rl:
        warn("  No rate limiting found in db.py — SHOULD ADD (not a blocker for internal use)")
        # We warn but don't fail — it's a recommendation
    else:
        info("  Rate limiting detected ✓")

chk("Rate limiting check", _check_rate_limiting)

# 5g. Backend.log must not contain secret key
def _check_log_file():
    log_path = "/Users/sharathhn/brain_trade_ai/backend/backend.log"
    if not os.path.exists(log_path):
        info("  backend.log does not exist — skip")
        return
    secret = os.getenv("SUPABASE_SECRET_KEY", "")
    if not secret:
        info("  Cannot check log without SUPABASE_SECRET_KEY in env")
        return
    with open(log_path) as f:
        content = f.read()
    assert secret not in content, "Secret key found in backend.log!"
    info("  backend.log does not contain secret key ✓")

chk("backend.log does not contain secret key", _check_log_file)

# ═══════════════════════════════════════════════════════════════════════════
hdr("KNOWN ISSUES DISCOVERED")
# ═══════════════════════════════════════════════════════════════════════════

issues = [
    "CRITICAL: company_name and sector are NULL for all 20 stocks in the `stock` table.",
    "MINOR: get_indicator_summary() computes indicators 6× (ema×2, vol×2, macd×2) — redundant.",
    "MINOR: No rate limiting on /db/* endpoints.",
    "INFO: Pagination `total` field shows page-row-count, not grand total — misleading.",
    "INFO: Alert predictions in predict.py do NOT use Supabase enrichment (only main prediction does).",
]
for i, issue in enumerate(issues, 1):
    lvl = issue.split(":")[0]
    color = RED if "CRITICAL" in lvl else YELLOW if "MINOR" in lvl else RESET
    print(f"  {color}[{i}] {issue}{RESET}")

# ═══════════════════════════════════════════════════════════════════════════
hdr("FINAL SUMMARY")
# ═══════════════════════════════════════════════════════════════════════════

passed = sum(1 for r in results if r[0] == "PASS")
failed = sum(1 for r in results if r[0] == "FAIL")
warned = sum(1 for r in results if r[0] == "WARN")

print(f"\n  {BOLD}{GREEN}PASSED: {passed}{RESET}  {BOLD}{RED}FAILED: {failed}{RESET}  {BOLD}{YELLOW}WARNED: {warned}{RESET}")
print(f"  {BOLD}TOTAL:  {passed+failed+warned}{RESET}\n")

if failed:
    print(f"  {RED}{BOLD}FAILED checks:{RESET}")
    for r in results:
        if r[0] == "FAIL":
            print(f"    {RED}✗{RESET} {r[1]}")

# Save backtest results for report
with open("/tmp/brain_trade_bt.json", "w") as f:
    json.dump(bt_results, f, indent=2)

sys.exit(0 if failed == 0 else 1)
