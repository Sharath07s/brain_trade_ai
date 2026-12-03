"""
services/graph_insights.py
Reusable AI-powered graph insight generator for BrainTrade AI.
Uses Google Gemini via the google-genai SDK (v2+).
Environment variable: Gemini_APIKey
Model: gemini-3.5-flash-lite
"""

import os
import json
import logging
from google import genai
from google.genai import errors as genai_errors

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Model selection — gemini-3.5-flash-lite confirmed working
# ---------------------------------------------------------------------------
GEMINI_MODEL = "gemini-3.5-flash-lite"

# ---------------------------------------------------------------------------
# Prompt templates — one per graph type
# ---------------------------------------------------------------------------
PROMPTS: dict[str, str] = {
    # ── Module 1: Historical Performance ──────────────────────────────────
    "historical_price": """You are a financial data analyst for BrainTrade AI.
Analyze the following historical stock price data for {symbol} ({company}) over the {period} period.

DATA SUPPLIED:
- Period: {period} ({start_date} to {end_date})
- Total Return: {total_return_pct}%
- Period High: {currency}{max_price}
- Period Low: {currency}{min_price}
- Last Close: {currency}{last_close}
- Opening price at start of period: {currency}{first_close}
- Number of price bars: {num_bars}
- 10 most recent closing prices: {recent_prices}

Analyze ONLY the data above. Do not invent prices or trends not supported by the numbers.
Provide insights on: overall price direction, major movements, best/worst sub-periods,
historical price zone observations (label as observations, not confirmed technical levels).

Respond ONLY with valid JSON — no markdown fences, no extra text:
{{
  "summary": "2-3 sentence overview of the price action based on the data supplied",
  "key_observations": ["observation 1", "observation 2", "observation 3", "observation 4"],
  "trend_interpretation": "What the price pattern indicates historically",
  "risk_note": "One sentence on data limitations or historical vs forward-looking cautions",
  "highlights": {{
    "best_period": "description based on data",
    "worst_period": "description based on data",
    "notable_move": "most significant price change observed"
  }}
}}""",

    "daily_returns": """You are a quantitative financial analyst for BrainTrade AI.
Analyze the following daily return data for {symbol} ({company}) over the {period} period.

DATA SUPPLIED:
- Period: {period} ({start_date} to {end_date})
- Total data points: {num_returns}
- Largest positive daily return: +{max_return}%
- Largest negative daily return: {min_return}%
- Average daily return: {avg_return}%
- Positive return days: {positive_days}
- Negative return days: {negative_days}
- Days with |return| > 2%: {large_move_days}
- 10 most recent daily returns: {recent_returns}

Analyze ONLY the data above. Provide insights on: return patterns, largest moves,
clustering of positive/negative returns, unusual movements.

Respond ONLY with valid JSON — no markdown fences, no extra text:
{{
  "summary": "2-3 sentence overview of return patterns from supplied data",
  "key_observations": ["observation 1", "observation 2", "observation 3", "observation 4"],
  "trend_interpretation": "What the return pattern indicates about trading behaviour",
  "risk_note": "One sentence on return volatility or data limitations",
  "highlights": {{
    "best_day": "largest gain context",
    "worst_day": "largest loss context",
    "pattern": "clustering or consistency observation"
  }}
}}""",

    "volume": """You are a financial market analyst for BrainTrade AI.
Analyze the following trading volume data for {symbol} ({company}) over the {period} period.

DATA SUPPLIED:
- Period: {period} ({start_date} to {end_date})
- Average volume: {avg_volume}
- Peak volume: {max_volume}
- Minimum volume: {min_volume}
- Number of data points: {num_bars}
- 10 most recent volume readings: {recent_volumes}
- Price direction during period: {price_direction}

Analyze ONLY the data above. Provide insights on: volume spikes, trading activity trends,
volume alongside price direction, cautious accumulation/distribution observations.

Respond ONLY with valid JSON — no markdown fences, no extra text:
{{
  "summary": "2-3 sentence overview of volume activity from supplied data",
  "key_observations": ["observation 1", "observation 2", "observation 3", "observation 4"],
  "trend_interpretation": "What volume pattern suggests about market participation",
  "risk_note": "One sentence on volume data limitations",
  "highlights": {{
    "peak_volume": "highest volume period description",
    "trend": "volume trend direction",
    "notable": "notable volume-price relationship"
  }}
}}""",

    # ── Module 2: Risk & Return ────────────────────────────────────────────
    "risk_return": """You are a quantitative risk analyst for BrainTrade AI.
Analyze the following risk and return metrics for {symbol} ({company}) over the {period} period.

METRICS SUPPLIED:
- Annualised Return: {ann_return_pct}%
- Annualised Volatility: {ann_volatility_pct}%
- Sharpe Ratio: {sharpe_ratio} (risk-free rate = 6.5%)
- Sortino Ratio: {sortino_ratio}
- Beta vs {benchmark}: {beta}
- Alpha (annualised): {alpha_pct}%
- Best Single Day: +{max_daily_gain_pct}%
- Worst Single Day: {max_daily_loss_pct}%
- Positive Days: {positive_days} out of {total_days} total

Analyze ONLY the data above. Provide insights on: return/risk trade-off, Sharpe/Sortino
interpretation, benchmark comparison, return consistency.

Respond ONLY with valid JSON — no markdown fences, no extra text:
{{
  "summary": "2-3 sentence risk-return overview from supplied metrics",
  "key_observations": ["observation 1", "observation 2", "observation 3", "observation 4"],
  "trend_interpretation": "What the risk-return profile indicates about this investment",
  "risk_note": "One sentence on key risk identified",
  "highlights": {{
    "sharpe_assessment": "Sharpe ratio interpretation",
    "volatility_assessment": "volatility level interpretation",
    "return_quality": "return consistency assessment"
  }}
}}""",

    "cumulative_return": """You are a financial analyst for BrainTrade AI.
Analyze the cumulative return trajectory for {symbol} ({company}) over the {period} period.

METRICS SUPPLIED:
- Final Cumulative Return: {final_cum_return}%
- Annualised Return: {ann_return_pct}%
- Period: {start_date} to {end_date}
- Data points: {num_points}
- Maximum interim cumulative gain: +{max_cum_return}%
- Maximum interim cumulative drawdown: {min_cum_return}%
- 10 most recent cumulative return values: {recent_cum}

Analyze ONLY the data above. Provide insights on trajectory, growth/decline phases,
return consistency, and overall performance trend.

Respond ONLY with valid JSON — no markdown fences, no extra text:
{{
  "summary": "2-3 sentence overview of cumulative return trajectory",
  "key_observations": ["observation 1", "observation 2", "observation 3", "observation 4"],
  "trend_interpretation": "What the cumulative return path indicates",
  "risk_note": "One caution: past cumulative return is not predictive of future returns",
  "highlights": {{
    "peak_return": "when and how much based on data",
    "worst_period": "largest interim decline",
    "recent_trend": "recent direction and strength"
  }}
}}""",

    "rolling_return": """You are a financial analyst for BrainTrade AI.
Analyze the 30-day rolling return data for {symbol} ({company}) over the {period} period.

METRICS SUPPLIED:
- Current 30-day Rolling Return: {current_rolling}%
- Maximum 30-day Rolling Return seen: +{max_rolling}%
- Minimum 30-day Rolling Return seen: {min_rolling}%
- Average 30-day Rolling Return: {avg_rolling}%
- Total observations: {num_points}
- Periods with positive 30-day return: {positive_rolling_count}
- Periods with negative 30-day return: {negative_rolling_count}

Analyze ONLY the data above. Provide insights on return consistency, positive/negative
streaks, and cyclical patterns.

Respond ONLY with valid JSON — no markdown fences, no extra text:
{{
  "summary": "2-3 sentence overview of rolling return behaviour",
  "key_observations": ["observation 1", "observation 2", "observation 3", "observation 4"],
  "trend_interpretation": "What rolling return pattern indicates about consistency",
  "risk_note": "One caution about interpreting rolling returns",
  "highlights": {{
    "best_window": "best 30-day rolling period observed",
    "worst_window": "worst 30-day rolling period observed",
    "consistency": "return stability assessment"
  }}
}}""",

    "returns_distribution": """You are a quantitative analyst for BrainTrade AI.
Analyze the daily returns distribution for {symbol} ({company}) over the {period} period.

METRICS SUPPLIED:
- Mean daily return: {mean_return}%
- Positive return days: {positive_days} ({positive_pct}%)
- Negative return days: {negative_days} ({negative_pct}%)
- Maximum daily gain: +{max_gain}%
- Maximum daily loss: {max_loss}%
- Days with |return| > 2%: {large_moves}
- Distribution shape estimate: {distribution_shape}

Analyze ONLY the data above. Provide insights on distribution shape, skewness, tail risk,
and win/loss ratio.

Respond ONLY with valid JSON — no markdown fences, no extra text:
{{
  "summary": "2-3 sentence overview of return distribution shape",
  "key_observations": ["observation 1", "observation 2", "observation 3", "observation 4"],
  "trend_interpretation": "What the distribution shape implies about risk and behaviour",
  "risk_note": "One sentence on tail risk or extreme move probability",
  "highlights": {{
    "skewness": "skew assessment from data",
    "tail_risk": "extreme move frequency assessment",
    "win_rate": "positive vs negative day ratio assessment"
  }}
}}""",

    # ── Module 3: Stock Comparisons ────────────────────────────────────────
    "comparison": """You are a comparative financial analyst for BrainTrade AI.
Analyze the following multi-stock comparison data over the {period} period.

STOCKS COMPARED: {symbols_list}

PER-STOCK METRICS:
{metrics_block}

Analyze ONLY the data above. Identify: best/worst performer, highest return vs highest risk,
risk-adjusted differences (Sharpe), relative volatility.

Respond ONLY with valid JSON — no markdown fences, no extra text:
{{
  "summary": "2-3 sentence comparative performance overview",
  "key_observations": ["observation 1", "observation 2", "observation 3", "observation 4"],
  "trend_interpretation": "What the comparison reveals about relative stock quality",
  "risk_note": "One caution about comparing stocks across different sectors or risk profiles",
  "highlights": {{
    "best_performer": "stock name and reason from data",
    "worst_performer": "stock name and reason from data",
    "best_risk_adjusted": "stock with best Sharpe ratio and assessment"
  }}
}}""",

    # ── Module 4: Drawdown Analysis ────────────────────────────────────────
    "drawdown": """You are a risk management analyst for BrainTrade AI.
Analyze the following drawdown data for {symbol} ({company}) over the {period} period.

METRICS SUPPLIED:
- Maximum Drawdown: {max_drawdown_pct}%
- Current Drawdown from peak: {current_drawdown_pct}%
- Current Running Peak: {currency}{current_peak}
- Number of identified drawdown periods: {num_periods}
- Longest drawdown duration: {longest_duration} days
- Longest recovery period: {longest_recovery} days
- Top 3 largest drawdowns: {top_drawdowns}

Analyze ONLY the data above. Provide insights on drawdown severity, recovery patterns,
current status, and historical resilience. Clearly label as historical — not predictions.

Respond ONLY with valid JSON — no markdown fences, no extra text:
{{
  "summary": "2-3 sentence overview of drawdown history from supplied data",
  "key_observations": ["observation 1", "observation 2", "observation 3", "observation 4"],
  "trend_interpretation": "What drawdown pattern indicates about historical resilience",
  "risk_note": "These are historical observations only — not predictions of future drawdowns",
  "highlights": {{
    "worst_drawdown": "maximum drawdown period description",
    "recovery_pattern": "typical recovery speed assessment",
    "current_status": "current drawdown status"
  }}
}}""",

    # ── Module 5: Volatility Analysis ─────────────────────────────────────
    "volatility": """You are a volatility analyst for BrainTrade AI.
Analyze the following volatility data for {symbol} ({company}) over the {period} period.

METRICS SUPPLIED:
- 20-Day Annualised Volatility: {vol_20d}%
- Full-Period Annualised Volatility: {vol_full}%
- Highest Volatility Point: {max_vol}% on {max_vol_date}
- Rolling window selected: {window}D
- Current volatility vs period average: {vol_vs_avg}
- Mean daily return: {mean_daily_return}%
- Positive days: {positive_days}
- Negative days: {negative_days}

Analyze ONLY the data above. Provide insights on: volatility trend, high/low volatility
periods, sudden spikes, clustering, and price stability.

Respond ONLY with valid JSON — no markdown fences, no extra text:
{{
  "summary": "2-3 sentence overview of volatility behaviour from supplied data",
  "key_observations": ["observation 1", "observation 2", "observation 3", "observation 4"],
  "trend_interpretation": "What volatility pattern indicates about price stability",
  "risk_note": "One caution: realized volatility is backward-looking, not a forecast",
  "highlights": {{
    "vol_trend": "current volatility trend direction",
    "spike_periods": "notable volatility spike description",
    "stability": "overall price stability assessment"
  }}
}}""",
}


# ---------------------------------------------------------------------------
# Core generation function
# ---------------------------------------------------------------------------

def generate_graph_insight(
    module: str,
    graph: str,
    symbol: str,
    period: str,
    chart_data: dict,
) -> dict:
    """
    Generate AI insights for a specific graph using Google Gemini.

    Returns a dict with keys: summary, key_observations, trend_interpretation,
    risk_note, highlights, module, graph, symbol, period.
    Raises RuntimeError on configuration failure, or passes through genai errors.
    """
    api_key = os.getenv("Gemini_APIKey")
    if not api_key:
        raise RuntimeError(
            "Gemini_APIKey environment variable is not set. "
            "Please configure your Google Gemini API key."
        )

    if graph not in PROMPTS:
        raise ValueError(
            f"Unknown graph key: {graph!r}. Available: {sorted(PROMPTS.keys())}"
        )

    # Fill prompt template with chart_data values
    template = PROMPTS[graph]
    try:
        prompt = template.format(**chart_data)
    except KeyError as exc:
        raise ValueError(f"Missing chart_data field for prompt: {exc}") from exc

    # System instruction for safe, grounded analysis
    system_instruction = (
        "You are a professional financial data analyst for BrainTrade AI. "
        "Analyze ONLY the numerical data provided to you. "
        "Never invent stock prices, metrics, or trends not present in the supplied data. "
        "Clearly distinguish historical observations from future predictions. "
        "Output ONLY valid JSON with no markdown code fences and no extra text. "
        "Do not begin your response with ```json or end with ```."
    )

    client = genai.Client(api_key=api_key)

    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config={
                "system_instruction": system_instruction,
                "temperature": 0.2,
                "max_output_tokens": 900,
            },
        )
    except genai_errors.ClientError as exc:
        status = getattr(exc, "status_code", None)
        if status == 429:
            raise RuntimeError("Gemini API rate limit reached. Please wait a moment and try again.") from exc
        if status == 403:
            raise RuntimeError("Gemini API key is invalid or quota exceeded.") from exc
        if status == 404:
            raise RuntimeError(f"Gemini model not available: {exc}") from exc
        raise RuntimeError(f"Gemini API error ({status}): please try again.") from exc
    except Exception as exc:
        raise RuntimeError(f"Failed to reach Gemini API: {exc}") from exc

    # Extract text
    raw = ""
    try:
        raw = response.text.strip()
    except Exception:
        pass

    if not raw:
        raise RuntimeError("Gemini returned an empty response. Please try again.")

    # Strip any accidental markdown fences
    for fence in ("```json", "```"):
        if raw.startswith(fence):
            raw = raw[len(fence):]
            break
    if raw.endswith("```"):
        raw = raw[:-3]
    raw = raw.strip()

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        logger.error("Gemini returned non-JSON for %s/%s: %s", symbol, graph, raw[:200])
        raise RuntimeError("Gemini response could not be parsed as JSON. Please try again.") from exc

    # Attach metadata
    parsed["module"] = module
    parsed["graph"] = graph
    parsed["symbol"] = symbol
    parsed["period"] = period
    return parsed
