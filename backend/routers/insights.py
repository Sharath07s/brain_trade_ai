"""
routers/insights.py
AI Graph Insights endpoint for BrainTrade AI.
POST /insights/graph  — receives chart data, returns Gemini-generated insights.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Any
import logging
import statistics

from services.graph_insights import generate_graph_insight

logger = logging.getLogger(__name__)

router = APIRouter()


# ---------------------------------------------------------------------------
# Request model
# ---------------------------------------------------------------------------

class InsightRequest(BaseModel):
    module: str                          # e.g. "historical"
    graph: str                           # e.g. "historical_price"
    symbol: str                          # e.g. "INFY.NS"
    company: str = ""
    period: str = "1Y"
    chart_data: dict[str, Any] = {}      # raw payload from the analysis endpoint


# ---------------------------------------------------------------------------
# Compact data extractors — one per graph type
# ---------------------------------------------------------------------------

def _safe(val, default="N/A"):
    return default if val is None else val


def _build_historical_price(symbol: str, company: str, period: str, raw: dict) -> dict:
    bars = raw.get("weekly_bars") or raw.get("daily_bars") or []
    closes = [b["close"] for b in bars if b.get("close") is not None]
    currency = "₹" if symbol.endswith(".NS") or symbol.endswith(".BO") else "$"
    return {
        "symbol": symbol, "company": company or symbol, "period": period,
        "start_date": _safe(raw.get("start_date")),
        "end_date": _safe(raw.get("end_date")),
        "total_return_pct": round(_safe(raw.get("total_return_pct"), 0), 2),
        "currency": currency,
        "max_price": round(_safe(raw.get("max_price"), 0), 2),
        "min_price": round(_safe(raw.get("min_price"), 0), 2),
        "last_close": round(_safe(raw.get("last_close"), 0), 2),
        "first_close": round(closes[0], 2) if closes else "N/A",
        "num_bars": len(bars),
        "recent_prices": [round(c, 2) for c in closes[-10:]] if closes else [],
    }


def _build_daily_returns(symbol: str, company: str, period: str, raw: dict) -> dict:
    rets = raw.get("daily_returns") or []
    vals = [r["return_pct"] for r in rets if r.get("return_pct") is not None]
    pos = [v for v in vals if v > 0]
    neg = [v for v in vals if v <= 0]
    large = [v for v in vals if abs(v) > 2]
    return {
        "symbol": symbol, "company": company or symbol, "period": period,
        "start_date": _safe(raw.get("start_date")),
        "end_date": _safe(raw.get("end_date")),
        "num_returns": len(vals),
        "max_return": round(max(vals), 2) if vals else 0,
        "min_return": round(min(vals), 2) if vals else 0,
        "avg_return": round(statistics.mean(vals), 4) if vals else 0,
        "positive_days": len(pos),
        "negative_days": len(neg),
        "large_move_days": len(large),
        "recent_returns": [round(v, 2) for v in vals[-10:]] if vals else [],
    }


def _build_volume(symbol: str, company: str, period: str, raw: dict) -> dict:
    bars = raw.get("weekly_bars") or raw.get("daily_bars") or []
    vols = [b["volume"] for b in bars if b.get("volume") is not None]
    total_ret = raw.get("total_return_pct", 0) or 0
    return {
        "symbol": symbol, "company": company or symbol, "period": period,
        "start_date": _safe(raw.get("start_date")),
        "end_date": _safe(raw.get("end_date")),
        "avg_volume": int(statistics.mean(vols)) if vols else 0,
        "max_volume": int(max(vols)) if vols else 0,
        "min_volume": int(min(vols)) if vols else 0,
        "num_bars": len(vols),
        "recent_volumes": [int(v) for v in vols[-10:]] if vols else [],
        "price_direction": "upward" if total_ret > 0 else "downward",
    }


def _build_risk_return(symbol: str, company: str, period: str, raw: dict) -> dict:
    total = (raw.get("positive_days") or 0) + (raw.get("negative_days") or 0)
    return {
        "symbol": symbol, "company": company or symbol, "period": period,
        "ann_return_pct": round(_safe(raw.get("ann_return_pct"), 0), 2),
        "ann_volatility_pct": round(_safe(raw.get("ann_volatility_pct"), 0), 2),
        "sharpe_ratio": round(_safe(raw.get("sharpe_ratio"), 0), 3),
        "sortino_ratio": round(_safe(raw.get("sortino_ratio"), 0), 3),
        "benchmark": _safe(raw.get("benchmark"), "NIFTY50"),
        "beta": round(_safe(raw.get("beta"), 0), 3),
        "alpha_pct": round(_safe(raw.get("alpha_pct"), 0), 2),
        "max_daily_gain_pct": round(_safe(raw.get("max_daily_gain_pct"), 0), 2),
        "max_daily_loss_pct": round(_safe(raw.get("max_daily_loss_pct"), 0), 2),
        "positive_days": _safe(raw.get("positive_days"), 0),
        "total_days": total,
    }


def _build_cumulative_return(symbol: str, company: str, period: str, raw: dict) -> dict:
    series = raw.get("cum_return_series") or []
    vals = [s["cum_return_pct"] for s in series if s.get("cum_return_pct") is not None]
    return {
        "symbol": symbol, "company": company or symbol, "period": period,
        "start_date": series[0]["date"] if series else "N/A",
        "end_date": series[-1]["date"] if series else "N/A",
        "final_cum_return": round(vals[-1], 2) if vals else 0,
        "ann_return_pct": round(_safe(raw.get("ann_return_pct"), 0), 2),
        "num_points": len(vals),
        "max_cum_return": round(max(vals), 2) if vals else 0,
        "min_cum_return": round(min(vals), 2) if vals else 0,
        "recent_cum": [round(v, 2) for v in vals[-10:]] if vals else [],
    }


def _build_rolling_return(symbol: str, company: str, period: str, raw: dict) -> dict:
    series = raw.get("rolling_30d_series") or []
    vals = [s["rolling_30d_return_pct"] for s in series if s.get("rolling_30d_return_pct") is not None]
    pos = [v for v in vals if v > 0]
    neg = [v for v in vals if v <= 0]
    return {
        "symbol": symbol, "company": company or symbol, "period": period,
        "current_rolling": round(vals[-1], 2) if vals else 0,
        "max_rolling": round(max(vals), 2) if vals else 0,
        "min_rolling": round(min(vals), 2) if vals else 0,
        "avg_rolling": round(statistics.mean(vals), 2) if vals else 0,
        "num_points": len(vals),
        "positive_rolling_count": len(pos),
        "negative_rolling_count": len(neg),
    }


def _build_returns_distribution(symbol: str, company: str, period: str, raw: dict) -> dict:
    all_rets = raw.get("daily_returns") or []
    vals = [r["return_pct"] for r in all_rets if r.get("return_pct") is not None]
    pos = [v for v in vals if v > 0]
    neg = [v for v in vals if v <= 0]
    total = len(vals) or 1
    large = [v for v in vals if abs(v) > 2]
    mean_val = statistics.mean(vals) if vals else 0
    if vals:
        med = statistics.median(vals)
        shape = "slightly right-skewed" if mean_val > med else "slightly left-skewed" if mean_val < med else "approximately symmetric"
    else:
        shape = "insufficient data"
    return {
        "symbol": symbol, "company": company or symbol, "period": period,
        "mean_return": round(mean_val, 4),
        "positive_days": len(pos), "negative_days": len(neg),
        "positive_pct": round(100 * len(pos) / total, 1),
        "negative_pct": round(100 * len(neg) / total, 1),
        "max_gain": round(max(vals), 2) if vals else 0,
        "max_loss": round(min(vals), 2) if vals else 0,
        "large_moves": len(large),
        "distribution_shape": shape,
    }


def _build_comparison(symbols: list[str], period: str, raw: dict) -> dict:
    rows = []
    data = raw.get("data") or {}
    for sym in symbols:
        d = data.get(sym)
        if d and not d.get("error"):
            rows.append({
                "symbol": sym,
                "company": d.get("company_name", sym),
                "total_return_pct": round(_safe(d.get("total_return_pct"), 0), 2),
                "ann_return_pct": round(_safe(d.get("ann_return_pct"), 0), 2),
                "ann_vol_pct": round(_safe(d.get("ann_vol_pct"), 0), 2),
                "sharpe_ratio": round(_safe(d.get("sharpe_ratio"), 0), 3),
            })
    metrics_block = "\n".join(
        f"- {r['symbol']} ({r['company']}): Total Return={r['total_return_pct']}%, "
        f"Ann Return={r['ann_return_pct']}%, Volatility={r['ann_vol_pct']}%, Sharpe={r['sharpe_ratio']}"
        for r in rows
    ) or "No data available for the selected stocks."
    return {
        "symbol": ", ".join(symbols),
        "company": ", ".join(r["company"] for r in rows),
        "period": period,
        "symbols_list": ", ".join(symbols),
        "metrics_block": metrics_block,
    }


def _build_drawdown(symbol: str, company: str, period: str, raw: dict) -> dict:
    currency = "₹" if symbol.endswith(".NS") or symbol.endswith(".BO") else "$"
    periods = raw.get("drawdown_periods") or []
    top3 = sorted(periods, key=lambda x: x.get("drawdown_pct", 0))[:3]
    top3_str = "; ".join(
        f"{d.get('trough_date','N/A')}: {round(d.get('drawdown_pct', 0), 2)}% (recovery {d.get('recovery_days','N/A')}d)"
        for d in top3
    ) or "none identified"
    durations  = [p.get("duration_days", 0) for p in periods if p.get("duration_days")]
    recoveries = [p.get("recovery_days", 0) for p in periods if p.get("recovery_days")]
    return {
        "symbol": symbol, "company": company or symbol, "period": period, "currency": currency,
        "max_drawdown_pct": round(_safe(raw.get("max_drawdown_pct"), 0), 2),
        "current_drawdown_pct": round(_safe(raw.get("current_drawdown_pct"), 0), 2),
        "current_peak": round(_safe(raw.get("current_peak"), 0), 2),
        "num_periods": len(periods),
        "longest_duration": max(durations) if durations else "N/A",
        "longest_recovery": max(recoveries) if recoveries else "N/A",
        "top_drawdowns": top3_str,
    }


def _build_volatility(symbol: str, company: str, period: str, raw: dict, window: int = 20) -> dict:
    max_vol_period = raw.get("max_vol_period") or {}
    rol_key = f"rolling_vol_{window}"
    rol = raw.get(rol_key) or []
    rol_vals = [r["vol_pct"] for r in rol if r.get("vol_pct") is not None]
    avg_rol = statistics.mean(rol_vals) if rol_vals else 0
    cur_vol = raw.get("ann_vol_20d_pct") or 0
    vs_avg = "above average" if cur_vol > avg_rol else ("below average" if cur_vol < avg_rol else "at average")
    daily_rets = raw.get("daily_returns_pct") or []
    dr_vals = [r["return_pct"] for r in daily_rets if r.get("return_pct") is not None]
    pos = [v for v in dr_vals if v > 0]
    neg = [v for v in dr_vals if v <= 0]
    return {
        "symbol": symbol, "company": company or symbol, "period": period,
        "vol_20d": round(_safe(raw.get("ann_vol_20d_pct"), 0), 2),
        "vol_full": round(_safe(raw.get("ann_vol_full_pct"), 0), 2),
        "max_vol": round(_safe(max_vol_period.get("vol_pct"), 0), 2),
        "max_vol_date": _safe(max_vol_period.get("date"), "N/A"),
        "window": window, "vol_vs_avg": vs_avg,
        "mean_daily_return": round(statistics.mean(dr_vals), 4) if dr_vals else 0,
        "positive_days": len(pos), "negative_days": len(neg),
    }


# ---------------------------------------------------------------------------
# POST /insights/graph
# ---------------------------------------------------------------------------

@router.post("/graph")
async def graph_insight(req: InsightRequest):
    """
    Generate AI insights for a specific graph using Google Gemini.
    Accepts the raw analysis payload; extracts compact stats per graph type,
    calls Gemini, returns structured insights.
    """
    symbol  = req.symbol.upper().strip()
    company = req.company or symbol
    period  = req.period
    raw     = req.chart_data
    graph   = req.graph

    try:
        if graph == "historical_price":
            cd = _build_historical_price(symbol, company, period, raw)
        elif graph == "daily_returns":
            cd = _build_daily_returns(symbol, company, period, raw)
        elif graph == "volume":
            cd = _build_volume(symbol, company, period, raw)
        elif graph == "risk_return":
            cd = _build_risk_return(symbol, company, period, raw)
        elif graph == "cumulative_return":
            cd = _build_cumulative_return(symbol, company, period, raw)
        elif graph == "rolling_return":
            cd = _build_rolling_return(symbol, company, period, raw)
        elif graph == "returns_distribution":
            cd = _build_returns_distribution(symbol, company, period, raw)
        elif graph == "comparison":
            symbols_list = [s.strip() for s in symbol.split(",") if s.strip()]
            cd = _build_comparison(symbols_list, period, raw)
        elif graph == "drawdown":
            cd = _build_drawdown(symbol, company, period, raw)
        elif graph == "volatility":
            cd = _build_volatility(symbol, company, period, raw,
                                   window=int(raw.get("window", 20)))
        else:
            raise HTTPException(status_code=400, detail=f"Unknown graph type: {graph!r}")

        result = generate_graph_insight(
            module=req.module,
            graph=graph,
            symbol=symbol,
            period=period,
            chart_data=cd,
        )
        return result

    except HTTPException:
        raise
    except RuntimeError as exc:
        logger.error("Gemini insights error [%s/%s]: %s", symbol, graph, exc)
        raise HTTPException(status_code=503, detail=str(exc))
    except ValueError as exc:
        logger.error("Insights value error [%s/%s]: %s", symbol, graph, exc)
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        logger.exception("Unexpected insights error [%s/%s]", symbol, graph)
        raise HTTPException(status_code=500, detail="Failed to generate insights. Please try again.")
