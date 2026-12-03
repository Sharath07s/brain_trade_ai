const API_BASE = "http://localhost:8000";

// ---------------------------------------------------------------------------
// Existing endpoints
// ---------------------------------------------------------------------------

export const getPrediction = async (symbol: string) => {
  const res = await fetch(`${API_BASE}/predict/${symbol}`);
  if (!res.ok) throw new Error("Failed to fetch prediction");
  return res.json();
};

export const getStock = async (symbol: string, timeframe: string = "1M") => {
  const res = await fetch(`${API_BASE}/stock/${symbol}?timeframe=${timeframe}`);
  if (!res.ok) throw new Error("Failed to fetch stock data");
  return res.json();
};

export const getSentiment = async (symbol: string) => {
  const res = await fetch(`${API_BASE}/sentiment/${symbol}`);
  if (!res.ok) throw new Error("Failed to fetch sentiment");
  return res.json();
};

export const getNews = async (symbol: string) => {
  const res = await fetch(`${API_BASE}/news/${symbol}`);
  if (!res.ok) throw new Error("Failed to fetch news");
  return res.json();
};

export const getGeneralNews = async () => {
  const res = await fetch(`${API_BASE}/news/general`);
  if (!res.ok) throw new Error("Failed to fetch general news");
  return res.json();
};

export const getAlerts = async () => {
  const res = await fetch(`${API_BASE}/predict/alerts`);
  if (!res.ok) throw new Error("Failed to fetch alerts");
  return res.json();
};

export const searchStocks = async (query: string) => {
  const res = await fetch(`${API_BASE}/search?q=${encodeURIComponent(query)}`);
  if (!res.ok) throw new Error("Failed to search stocks");
  return res.json();
};

export const getMarketIndices = async () => {
  const res = await fetch(`${API_BASE}/stock/indices`);
  if (!res.ok) throw new Error("Failed to fetch market indices");
  return res.json();
};

export const getIndianGrowthStocks = async () => {
  const res = await fetch(`${API_BASE}/stock/indian-growth`);
  if (!res.ok) throw new Error("Failed to fetch top indian growth stocks");
  return res.json();
};

export const getSocialFeed = async (symbol: string) => {
  const res = await fetch(`${API_BASE}/social/social-feed/${symbol}`);
  if (!res.ok) throw new Error("Failed to fetch social feed");
  return res.json();
};

// ---------------------------------------------------------------------------
// Supabase database endpoints
// ---------------------------------------------------------------------------

export const getDbStatus = async () => {
  const res = await fetch(`${API_BASE}/db/status`);
  if (!res.ok) throw new Error("Failed to fetch DB status");
  return res.json();
};

export const getDbSymbols = async (activeOnly = true) => {
  const res = await fetch(`${API_BASE}/db/symbols?active_only=${activeOnly}`);
  if (!res.ok) throw new Error("Failed to fetch DB symbols");
  return res.json();
};

export const getDbStockDetails = async (symbol: string) => {
  const res = await fetch(`${API_BASE}/db/stock/${encodeURIComponent(symbol)}`);
  if (!res.ok) throw new Error(`Failed to fetch DB details for ${symbol}`);
  return res.json();
};

export const getDbLatestPrice = async (symbol: string) => {
  const res = await fetch(`${API_BASE}/db/stock/${encodeURIComponent(symbol)}/latest`);
  if (!res.ok) throw new Error(`Failed to fetch latest price for ${symbol}`);
  return res.json();
};

export const getDbHistory = async (
  symbol: string,
  params: { start_date?: string; end_date?: string; page?: number; page_size?: number } = {}
) => {
  const qs = new URLSearchParams();
  if (params.start_date) qs.set("start_date", params.start_date);
  if (params.end_date)   qs.set("end_date",   params.end_date);
  if (params.page)       qs.set("page",       String(params.page));
  if (params.page_size)  qs.set("page_size",  String(params.page_size));
  const res = await fetch(`${API_BASE}/db/stock/${encodeURIComponent(symbol)}/history?${qs}`);
  if (!res.ok) throw new Error(`Failed to fetch history for ${symbol}`);
  return res.json();
};

export const getDbOhlcv = async (
  symbol: string,
  params: { start_date?: string; end_date?: string; page?: number; page_size?: number } = {}
) => {
  const qs = new URLSearchParams();
  if (params.start_date) qs.set("start_date", params.start_date);
  if (params.end_date)   qs.set("end_date",   params.end_date);
  if (params.page)       qs.set("page",       String(params.page));
  if (params.page_size)  qs.set("page_size",  String(params.page_size));
  const res = await fetch(`${API_BASE}/db/stock/${encodeURIComponent(symbol)}/ohlcv?${qs}`);
  if (!res.ok) throw new Error(`Failed to fetch OHLCV for ${symbol}`);
  return res.json();
};

export const getDbDividends = async (symbol: string) => {
  const res = await fetch(`${API_BASE}/db/stock/${encodeURIComponent(symbol)}/dividends`);
  if (!res.ok) throw new Error(`Failed to fetch dividends for ${symbol}`);
  return res.json();
};

export const getDbIndicators = async (
  symbol: string,
  params: { start_date?: string; end_date?: string; limit?: number } = {}
) => {
  const qs = new URLSearchParams();
  if (params.start_date) qs.set("start_date", params.start_date);
  if (params.end_date)   qs.set("end_date",   params.end_date);
  if (params.limit)      qs.set("limit",      String(params.limit));
  const res = await fetch(`${API_BASE}/db/stock/${encodeURIComponent(symbol)}/indicator-summary?${qs}`);
  if (!res.ok) throw new Error(`Failed to fetch indicators for ${symbol}`);
  return res.json();
};

export const getDbCompare = async (symbols: string[]) => {
  const res = await fetch(`${API_BASE}/db/compare?symbols=${symbols.map(encodeURIComponent).join(",")}`);
  if (!res.ok) throw new Error("Failed to fetch comparison data");
  return res.json();
};

export const getDbCompareHistory = async (
  symbols: string[],
  params: { start_date?: string; end_date?: string; limit?: number } = {}
) => {
  const qs = new URLSearchParams({ symbols: symbols.join(",") });
  if (params.start_date) qs.set("start_date", params.start_date);
  if (params.end_date)   qs.set("end_date",   params.end_date);
  if (params.limit)      qs.set("limit",      String(params.limit));
  const res = await fetch(`${API_BASE}/db/compare/history?${qs}`);
  if (!res.ok) throw new Error("Failed to fetch comparison history");
  return res.json();
};

// ---------------------------------------------------------------------------
// Quantitative analysis endpoints
// ---------------------------------------------------------------------------

type AnalysisPeriod = "1M" | "3M" | "6M" | "1Y" | "3Y" | "5Y" | "ALL";

export const getAnalysisHistorical = async (
  symbol: string,
  period: AnalysisPeriod = "1Y",
  startDate?: string,
  endDate?: string
) => {
  const qs = new URLSearchParams({ period });
  if (startDate) qs.set("start_date", startDate);
  if (endDate)   qs.set("end_date",   endDate);
  const res = await fetch(`${API_BASE}/analysis/${encodeURIComponent(symbol)}/historical?${qs}`);
  if (!res.ok) throw new Error(`Historical data unavailable for ${symbol}`);
  return res.json();
};

export const getAnalysisRiskReturn = async (
  symbol: string,
  period: AnalysisPeriod = "1Y",
  benchmark = "NIFTY50.NS",
  startDate?: string,
  endDate?: string
) => {
  const qs = new URLSearchParams({ period, benchmark });
  if (startDate) qs.set("start_date", startDate);
  if (endDate)   qs.set("end_date",   endDate);
  const res = await fetch(`${API_BASE}/analysis/${encodeURIComponent(symbol)}/risk-return?${qs}`);
  if (!res.ok) throw new Error(`Risk/return data unavailable for ${symbol}`);
  return res.json();
};

export const getAnalysisDrawdown = async (
  symbol: string,
  period: AnalysisPeriod = "3Y",
  startDate?: string,
  endDate?: string
) => {
  const qs = new URLSearchParams({ period });
  if (startDate) qs.set("start_date", startDate);
  if (endDate)   qs.set("end_date",   endDate);
  const res = await fetch(`${API_BASE}/analysis/${encodeURIComponent(symbol)}/drawdown?${qs}`);
  if (!res.ok) throw new Error(`Drawdown data unavailable for ${symbol}`);
  return res.json();
};

export const getAnalysisVolatility = async (
  symbol: string,
  period: AnalysisPeriod = "1Y",
  startDate?: string,
  endDate?: string
) => {
  const qs = new URLSearchParams({ period });
  if (startDate) qs.set("start_date", startDate);
  if (endDate)   qs.set("end_date",   endDate);
  const res = await fetch(`${API_BASE}/analysis/${encodeURIComponent(symbol)}/volatility?${qs}`);
  if (!res.ok) throw new Error(`Volatility data unavailable for ${symbol}`);
  return res.json();
};

export const getAnalysisCompare = async (
  symbols: string[],
  period: AnalysisPeriod = "1Y",
  startDate?: string,
  endDate?: string
) => {
  const qs = new URLSearchParams({ symbols: symbols.join(","), period });
  if (startDate) qs.set("start_date", startDate);
  if (endDate)   qs.set("end_date",   endDate);
  const res = await fetch(`${API_BASE}/analysis/compare?${qs}`);
  if (!res.ok) throw new Error("Comparison data unavailable");
  return res.json();
};

// ---------------------------------------------------------------------------
// AI Graph Insights
// ---------------------------------------------------------------------------

export interface GraphInsightRequest {
  module: string;
  graph: string;
  symbol: string;
  company?: string;
  period: string;
  chart_data: Record<string, unknown>;
}

export interface GraphInsightResponse {
  module: string;
  graph: string;
  symbol: string;
  period: string;
  summary: string;
  key_observations: string[];
  trend_interpretation: string;
  risk_note: string;
  highlights: Record<string, string>;
}

export const getGraphInsights = async (req: GraphInsightRequest): Promise<GraphInsightResponse> => {
  const res = await fetch(`${API_BASE}/insights/graph`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(req),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error((err as any).detail || 'Failed to generate AI insights');
  }
  return res.json();
};
