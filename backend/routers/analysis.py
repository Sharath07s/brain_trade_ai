"""
routers/analysis.py – Quantitative analysis endpoints for the five dashboard modules.

All computations are performed in Python from Supabase historical OHLCV data.
No mock data is generated.

Architecture: each endpoint delegates to a pure _compute_* function that can be
called directly in tests without FastAPI Query injection.

Endpoints:
  GET /analysis/{symbol}/historical    – OHLCV bars for a given period
  GET /analysis/{symbol}/risk-return   – Sharpe, Sortino, Beta, Alpha, ann-vol
  GET /analysis/{symbol}/drawdown      – MDD, underwater series
  GET /analysis/{symbol}/volatility    – rolling volatility series (20/30/60d)
  GET /analysis/compare                – normalised multi-stock comparison
"""

import math
import statistics
import logging
from typing import Optional
from datetime import date, timedelta
from fastapi import APIRouter, Query, HTTPException

from database.database_service import fetch_all_price_history, fetch_stock_by_symbol

logger = logging.getLogger(__name__)
router = APIRouter()

TRADING_DAYS   = 252
RISK_FREE_RATE = 0.065          # India 10-yr Gsec ≈ 6.5 % (annualised)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

# Cache the last available date in the DB so period calculations are correct
# even when the system clock is ahead of the latest data.
_latest_db_date_cache: Optional[str] = None

def _latest_db_date() -> Optional[str]:
    """Return the most recent date available across all stocks in the DB (cached)."""
    global _latest_db_date_cache
    if _latest_db_date_cache:
        return _latest_db_date_cache
    try:
        from database.supabase_client import get_service_client
        client = get_service_client()
        if not client:
            return None
        r = (client.table("stock_price_daily")
             .select("date")
             .order("date", desc=True)
             .limit(1)
             .execute())
        if r.data:
            _latest_db_date_cache = r.data[0]["date"]
            return _latest_db_date_cache
    except Exception:
        pass
    return None


def _period_to_start(period: str) -> Optional[str]:
    """
    Convert e.g. '1Y' → ISO date string for the start of that window.
    Anchors to the latest available DB date so the calculation is correct
    even when the system clock is ahead of the most recent data.
    """
    # Anchor to max(today, latest_db_date) → whichever is earlier
    db_latest = _latest_db_date()
    if db_latest:
        anchor = min(date.today(), date.fromisoformat(db_latest))
    else:
        anchor = date.today()

    mapping = {
        "1M":  anchor - timedelta(days=30),
        "3M":  anchor - timedelta(days=90),
        "6M":  anchor - timedelta(days=180),
        "1Y":  anchor - timedelta(days=365),
        "3Y":  anchor - timedelta(days=365 * 3),
        "5Y":  anchor - timedelta(days=365 * 5),
        "ALL": None,
    }
    start = mapping.get(period.upper())
    return str(start) if start else None


def _get_ohlcv_rows(symbol: str, start_date: Optional[str], end_date: Optional[str]) -> list[dict]:
    return [r for r in fetch_all_price_history(symbol, start_date=start_date, end_date=end_date)
            if r.get("close") is not None]


def _daily_returns(closes: list[float]) -> list[float]:
    return [(closes[i] - closes[i - 1]) / closes[i - 1] for i in range(1, len(closes))]


def _ann_vol(returns: list[float]) -> float:
    return statistics.stdev(returns) * math.sqrt(TRADING_DAYS) if len(returns) >= 2 else 0.0


def _ann_return(returns: list[float]) -> float:
    if not returns:
        return 0.0
    total = 1.0
    for r in returns:
        total *= (1 + r)
    return total ** (TRADING_DAYS / len(returns)) - 1


def _sharpe(ann_ret: float, ann_vol: float) -> Optional[float]:
    return (ann_ret - RISK_FREE_RATE) / ann_vol if ann_vol else None


def _sortino(returns: list[float], ann_ret: float) -> Optional[float]:
    down = [r for r in returns if r < 0]
    if len(down) < 2:
        return None
    ds = statistics.stdev(down) * math.sqrt(TRADING_DAYS)
    return (ann_ret - RISK_FREE_RATE) / ds if ds else None


def _beta_alpha(stock_ret: list[float], bench_ret: list[float]) -> tuple:
    n = min(len(stock_ret), len(bench_ret))
    if n < 10:
        return None, None
    s, b = stock_ret[-n:], bench_ret[-n:]
    ms, mb = sum(s) / n, sum(b) / n
    cov  = sum((s[i] - ms) * (b[i] - mb) for i in range(n)) / (n - 1)
    var_b = sum((b[i] - mb) ** 2 for i in range(n)) / (n - 1)
    if var_b == 0:
        return None, None
    beta  = cov / var_b
    alpha = (ms - beta * mb) * TRADING_DAYS
    return round(beta, 4), round(alpha, 4)


def _rolling_vol_series(returns: list[float], dates: list[str], window: int) -> list[dict]:
    return [
        {"date": dates[i], "vol_pct": round(statistics.stdev(returns[i - window + 1 : i + 1]) * math.sqrt(TRADING_DAYS) * 100, 4)}
        for i in range(window - 1, len(returns))
    ]


def _drawdown_series(closes: list[float], dates: list[str]) -> list[dict]:
    series, peak = [], closes[0]
    for i, c in enumerate(closes):
        if c > peak:
            peak = c
        series.append({"date": dates[i], "close": round(c, 4), "peak": round(peak, 4),
                        "drawdown_pct": round((c - peak) / peak * 100, 4)})
    return series


# ---------------------------------------------------------------------------
# Pure computation functions (callable without FastAPI injection)
# ---------------------------------------------------------------------------

def compute_historical(symbol: str, period: str = "1Y",
                        start_date: Optional[str] = None, end_date: Optional[str] = None) -> dict:
    if not start_date:
        start_date = _period_to_start(period)

    stock_meta = fetch_stock_by_symbol(symbol.upper())
    if not stock_meta:
        raise HTTPException(404, f"Symbol '{symbol}' not found in database.")

    rows = _get_ohlcv_rows(symbol.upper(), start_date, end_date)
    if not rows:
        raise HTTPException(404, f"No historical data for '{symbol}' in the requested period.")

    closes = [float(r["close"]) for r in rows]
    dates  = [r["date"] for r in rows]

    # Weekly bars: keep last trading day of each ISO week
    weekly: dict[str, dict] = {}
    for r in rows:
        d_obj = date.fromisoformat(r["date"])
        wk = f"{d_obj.isocalendar().year}-W{d_obj.isocalendar().week:02d}"
        weekly[wk] = r

    daily_ret = _daily_returns(closes)

    return {
        "symbol":           symbol.upper(),
        "company_name":     stock_meta.get("company_name", symbol),
        "period":           period,
        "start_date":       dates[0],
        "end_date":         dates[-1],
        "first_close":      round(closes[0], 2),
        "last_close":       round(closes[-1], 2),
        "total_return_pct": round((closes[-1] - closes[0]) / closes[0] * 100, 4),
        "max_price":        round(max(float(r["high"]) for r in rows if r.get("high")), 2),
        "min_price":        round(min(float(r["low"])  for r in rows if r.get("low")),  2),
        "bar_count":        len(rows),
        "daily_bars":       [{"date": r["date"], "open": r["open"], "high": r["high"],
                              "low": r["low"], "close": r["close"], "volume": r["volume"]} for r in rows],
        "weekly_bars":      [{"date": v["date"], "open": v["open"], "high": v["high"],
                              "low": v["low"], "close": v["close"], "volume": v["volume"]}
                             for v in weekly.values()],
        "daily_returns":    [{"date": dates[i + 1], "return_pct": round(r * 100, 4)}
                             for i, r in enumerate(daily_ret)],
    }


def compute_risk_return(symbol: str, period: str = "1Y",
                         start_date: Optional[str] = None, end_date: Optional[str] = None,
                         benchmark: str = "NIFTY50.NS") -> dict:
    if not start_date:
        start_date = _period_to_start(period)

    rows = _get_ohlcv_rows(symbol.upper(), start_date, end_date)
    if len(rows) < 10:
        raise HTTPException(404, f"Insufficient data for '{symbol}'.")

    closes = [float(r["close"]) for r in rows]
    dates  = [r["date"] for r in rows]

    daily_ret = _daily_returns(closes)
    ann_ret   = _ann_return(daily_ret)
    ann_vol_v = _ann_vol(daily_ret)
    sharpe_v  = _sharpe(ann_ret, ann_vol_v)
    sortino_v = _sortino(daily_ret, ann_ret)

    # Cumulative returns
    cum, cum_ret = 1.0, []
    for i, r in enumerate(daily_ret):
        cum *= (1 + r)
        cum_ret.append({"date": dates[i + 1], "cum_return_pct": round((cum - 1) * 100, 4)})

    # Rolling 30d
    rolling_30 = [{"date": dates[i + 1], "rolling_30d_return_pct": round(sum(daily_ret[i - 29 : i + 1]) * 100, 4)}
                  for i in range(29, len(daily_ret))]

    # Returns histogram
    if daily_ret:
        min_r = min(daily_ret) * 100
        max_r = max(daily_ret) * 100
        bs = (max_r - min_r) / 20 if max_r != min_r else 0.5
        buckets: dict[str, int] = {}
        for r in daily_ret:
            b = str(round(min_r + math.floor((r * 100 - min_r) / bs) * bs, 2)) if bs > 0 else str(round(r * 100, 2))
            buckets[b] = buckets.get(b, 0) + 1
        hist_data = [{"return_pct": float(k), "count": v}
                     for k, v in sorted(buckets.items(), key=lambda x: float(x[0]))]
    else:
        hist_data = []

    # Beta/Alpha vs benchmark
    bench_rows = _get_ohlcv_rows(benchmark.upper(), start_date, end_date)
    bench_ret  = _daily_returns([float(r["close"]) for r in bench_rows])
    beta_v, alpha_v = _beta_alpha(daily_ret, bench_ret)

    return {
        "symbol":              symbol.upper(),
        "period":              period,
        "start_date":          dates[0],
        "end_date":            dates[-1],
        "risk_free_rate":      RISK_FREE_RATE,
        "benchmark":           benchmark,
        "ann_return_pct":      round(ann_ret * 100, 4),
        "ann_volatility_pct":  round(ann_vol_v * 100, 4),
        "sharpe_ratio":        round(sharpe_v, 4) if sharpe_v is not None else None,
        "sortino_ratio":       round(sortino_v, 4) if sortino_v is not None else None,
        "beta":                beta_v,
        "alpha_pct":           round(alpha_v * 100, 4) if alpha_v is not None else None,
        "max_daily_gain_pct":  round(max(daily_ret) * 100, 4) if daily_ret else None,
        "max_daily_loss_pct":  round(min(daily_ret) * 100, 4) if daily_ret else None,
        "positive_days":       sum(1 for r in daily_ret if r > 0),
        "negative_days":       sum(1 for r in daily_ret if r < 0),
        "cum_return_series":       cum_ret,
        "rolling_30d_series":      rolling_30,
        "returns_distribution":    hist_data,
        "daily_returns_pct":       [{"date": dates[i + 1], "return_pct": round(r * 100, 4)}
                                    for i, r in enumerate(daily_ret)],
    }


def compute_drawdown(symbol: str, period: str = "3Y",
                      start_date: Optional[str] = None, end_date: Optional[str] = None) -> dict:
    if not start_date:
        start_date = _period_to_start(period)

    rows = _get_ohlcv_rows(symbol.upper(), start_date, end_date)
    if len(rows) < 10:
        raise HTTPException(404, f"Insufficient data for drawdown analysis of '{symbol}'.")

    closes = [float(r["close"]) for r in rows]
    dates  = [r["date"] for r in rows]
    series = _drawdown_series(closes, dates)
    mdd    = min(s["drawdown_pct"] for s in series)

    # Identify drawdown periods (trough-to-recovery)
    dd_periods, in_dd, start_i, trough_i = [], False, None, None
    for i, s in enumerate(series):
        if not in_dd and s["drawdown_pct"] < 0:
            in_dd, start_i, trough_i = True, i, i
        elif in_dd:
            if s["drawdown_pct"] < series[trough_i]["drawdown_pct"]:
                trough_i = i
            if s["drawdown_pct"] >= -0.01:
                dd_periods.append({
                    "peak_date":     dates[start_i],
                    "trough_date":   dates[trough_i],
                    "recovery_date": dates[i],
                    "peak_price":    round(closes[start_i], 2),
                    "trough_price":  round(closes[trough_i], 2),
                    "drawdown_pct":  round(series[trough_i]["drawdown_pct"], 4),
                    "duration_days": i - start_i,
                    "recovery_days": i - trough_i,
                })
                in_dd = False

    dd_periods.sort(key=lambda x: x["drawdown_pct"])

    return {
        "symbol":               symbol.upper(),
        "period":               period,
        "start_date":           dates[0],
        "end_date":             dates[-1],
        "max_drawdown_pct":     round(mdd, 4),
        "current_drawdown_pct": round(series[-1]["drawdown_pct"], 4),
        "current_peak":         round(series[-1]["peak"], 2),
        "current_price":        round(closes[-1], 2),
        "drawdown_series":      series,
        "drawdown_periods":     dd_periods[:10],
    }


def compute_volatility(symbol: str, period: str = "1Y",
                        start_date: Optional[str] = None, end_date: Optional[str] = None) -> dict:
    if not start_date:
        start_date = _period_to_start(period)

    rows = _get_ohlcv_rows(symbol.upper(), start_date, end_date)
    if len(rows) < 20:
        raise HTTPException(404, f"Insufficient data for volatility analysis of '{symbol}'.")

    closes = [float(r["close"]) for r in rows]
    dates  = [r["date"] for r in rows]

    daily_ret = _daily_returns(closes)
    ret_dates = dates[1:]

    ann_vol_20 = statistics.stdev(daily_ret[-20:]) * math.sqrt(TRADING_DAYS) * 100 if len(daily_ret) >= 20 else None
    ann_vol_full = statistics.stdev(daily_ret) * math.sqrt(TRADING_DAYS) * 100 if len(daily_ret) >= 2 else None

    vol_20 = _rolling_vol_series(daily_ret, ret_dates, 20)
    vol_30 = _rolling_vol_series(daily_ret, ret_dates, 30) if len(daily_ret) >= 30 else []
    vol_60 = _rolling_vol_series(daily_ret, ret_dates, 60) if len(daily_ret) >= 60 else []

    # Price vs 20d vol
    price_vs_vol = []
    for entry in vol_20:
        idx = ret_dates.index(entry["date"]) + 1
        price_vs_vol.append({"date": entry["date"], "close": round(closes[idx], 2), "vol_pct": entry["vol_pct"]})

    return {
        "symbol":           symbol.upper(),
        "period":           period,
        "start_date":       dates[0],
        "end_date":         dates[-1],
        "ann_vol_20d_pct":  round(ann_vol_20, 4) if ann_vol_20 else None,
        "ann_vol_full_pct": round(ann_vol_full, 4) if ann_vol_full else None,
        "rolling_vol_20":   vol_20,
        "rolling_vol_30":   vol_30,
        "rolling_vol_60":   vol_60,
        "max_vol_period":   max(vol_20, key=lambda x: x["vol_pct"]) if vol_20 else None,
        "min_vol_period":   min(vol_20, key=lambda x: x["vol_pct"]) if vol_20 else None,
        "daily_returns_pct": [{"date": ret_dates[i], "return_pct": round(r * 100, 4)}
                               for i, r in enumerate(daily_ret)],
        "price_vs_vol":     price_vs_vol,
        "note":             "Realized historical volatility only. Implied volatility is not available.",
    }


def compute_compare(sym_list: list[str], period: str = "1Y",
                     start_date: Optional[str] = None, end_date: Optional[str] = None) -> dict:
    if not start_date:
        start_date = _period_to_start(period)

    result: dict[str, dict] = {}
    for sym in sym_list:
        rows = _get_ohlcv_rows(sym, start_date, end_date)
        if not rows:
            result[sym] = {"error": f"No data for {sym} in period"}
            continue

        closes = [float(r["close"]) for r in rows]
        dates  = [r["date"] for r in rows]
        base   = closes[0]

        daily_ret = _daily_returns(closes)
        ann_ret   = _ann_return(daily_ret)
        ann_vol_v = _ann_vol(daily_ret)
        sharpe_v  = _sharpe(ann_ret, ann_vol_v)

        stock_meta = fetch_stock_by_symbol(sym)
        result[sym] = {
            "symbol":           sym,
            "company_name":     stock_meta.get("company_name", sym) if stock_meta else sym,
            "sector":           stock_meta.get("sector", "") if stock_meta else "",
            "start_price":      round(base, 2),
            "end_price":        round(closes[-1], 2),
            "total_return_pct": round((closes[-1] - base) / base * 100, 4),
            "ann_return_pct":   round(ann_ret * 100, 4),
            "ann_vol_pct":      round(ann_vol_v * 100, 4),
            "sharpe_ratio":     round(sharpe_v, 4) if sharpe_v else None,
            "bar_count":        len(rows),
            "norm_series":      [{"date": dates[i], "value": round(closes[i] / base * 100, 4)} for i in range(len(closes))],
            "pct_series":       [{"date": dates[i], "pct_return": round((closes[i] - base) / base * 100, 4)} for i in range(len(closes))],
        }

    return {"symbols": sym_list, "period": period, "start_date": start_date, "data": result}


# ---------------------------------------------------------------------------
# FastAPI endpoints – thin wrappers over the pure compute functions
# ---------------------------------------------------------------------------

@router.get("/{symbol}/historical")
def historical_performance(
    symbol:     str,
    period:     str           = Query("1Y", description="1M | 3M | 6M | 1Y | 3Y | 5Y | ALL"),
    start_date: Optional[str] = Query(None, description="Override: YYYY-MM-DD"),
    end_date:   Optional[str] = Query(None, description="Override: YYYY-MM-DD"),
):
    return compute_historical(symbol, period, start_date, end_date)


@router.get("/{symbol}/risk-return")
def risk_return(
    symbol:     str,
    period:     str           = Query("1Y"),
    start_date: Optional[str] = Query(None),
    end_date:   Optional[str] = Query(None),
    benchmark:  str           = Query("NIFTY50.NS"),
):
    return compute_risk_return(symbol, period, start_date, end_date, benchmark)


@router.get("/{symbol}/drawdown")
def drawdown_analysis(
    symbol:     str,
    period:     str           = Query("3Y"),
    start_date: Optional[str] = Query(None),
    end_date:   Optional[str] = Query(None),
):
    return compute_drawdown(symbol, period, start_date, end_date)


@router.get("/{symbol}/volatility")
def volatility_analysis(
    symbol:     str,
    period:     str           = Query("1Y"),
    start_date: Optional[str] = Query(None),
    end_date:   Optional[str] = Query(None),
):
    return compute_volatility(symbol, period, start_date, end_date)


@router.get("/compare")
def compare_stocks(
    symbols:    str           = Query(..., description="Comma-separated list e.g. TCS.NS,INFY.NS"),
    period:     str           = Query("1Y"),
    start_date: Optional[str] = Query(None),
    end_date:   Optional[str] = Query(None),
):
    sym_list = [s.strip().upper() for s in symbols.split(",") if s.strip()]
    if not sym_list:
        raise HTTPException(400, "Provide at least one symbol.")
    if len(sym_list) > 8:
        raise HTTPException(400, "Maximum 8 symbols for comparison.")
    return compute_compare(sym_list, period, start_date, end_date)
