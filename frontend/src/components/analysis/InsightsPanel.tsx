/**
 * analysis/InsightsPanel.tsx
 * Reusable AI Insights trigger button + slide-in drawer for all 5 analysis modules.
 *
 * Usage:
 *   <AIInsightsButton
 *     module="historical"
 *     graph="historical_price"
 *     symbol={symbol}
 *     company={data?.company_name}
 *     period={period}
 *     chartData={data}
 *   />
 */
import React, { useState, useRef, useEffect, useCallback } from 'react';
import { X, RefreshCw, Sparkles, AlertCircle, ChevronRight } from 'lucide-react';
import { getGraphInsights } from '../../services/api';
import type { GraphInsightResponse } from '../../services/api';

// ─── Types ────────────────────────────────────────────────────────────────────

interface AIInsightsButtonProps {
  module: string;
  graph: string;
  symbol: string;
  company?: string;
  period: string;
  chartData: Record<string, unknown> | null | undefined;
}

// ─── Cache key ────────────────────────────────────────────────────────────────

function cacheKey(symbol: string, graph: string, period: string) {
  return `${symbol}::${graph}::${period}`;
}

// ─── Graph label map ──────────────────────────────────────────────────────────

const GRAPH_LABELS: Record<string, string> = {
  historical_price:    'Historical Price',
  daily_returns:       'Daily Returns',
  volume:              'Volume',
  risk_return:         'Risk vs Return',
  cumulative_return:   'Cumulative Return',
  rolling_return:      'Rolling Return',
  returns_distribution:'Returns Distribution',
  comparison:          'Stock Comparison',
  drawdown:            'Drawdown',
  volatility:          'Volatility',
};

// ─── Section wrapper ──────────────────────────────────────────────────────────

const Section: React.FC<{ title: string; children: React.ReactNode }> = ({ title, children }) => (
  <div>
    <p className="text-[10px] font-bold uppercase tracking-widest text-cyan-400 mb-2">{title}</p>
    {children}
  </div>
);

// ─── Insights Drawer ──────────────────────────────────────────────────────────

interface DrawerProps {
  open: boolean;
  onClose: () => void;
  onRegenerate: () => void;
  loading: boolean;
  error: string;
  insight: GraphInsightResponse | null;
  graphLabel: string;
  symbol: string;
  period: string;
}

const InsightsDrawer: React.FC<DrawerProps> = ({
  open, onClose, onRegenerate, loading, error, insight, graphLabel, symbol, period,
}) => {
  useEffect(() => {
    if (!open) return;
    const handler = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose(); };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 z-40"
        style={{ background: 'rgba(0,0,0,0.6)', backdropFilter: 'blur(4px)' }}
        onClick={onClose}
      />

      {/* Drawer */}
      <div
        className="fixed right-0 top-0 h-full z-50 flex flex-col"
        style={{
          width: 'min(420px, 92vw)',
          background: '#0d1117',
          borderLeft: '1px solid rgba(255,255,255,0.1)',
          boxShadow: '-8px 0 32px rgba(0,0,0,0.6)',
          animation: 'btSlideIn 0.22s ease',
        }}
      >
        {/* Header */}
        <div style={{ borderBottom: '1px solid rgba(255,255,255,0.08)', background: 'rgba(255,255,255,0.03)' }}
          className="flex items-center justify-between px-5 py-4 shrink-0">
          <div className="flex items-center gap-2.5">
            <Sparkles size={16} style={{ color: '#06b6d4' }} />
            <div>
              <p className="text-white font-bold text-sm leading-tight">AI Graph Insights</p>
              <p className="text-xs leading-tight mt-0.5" style={{ color: 'rgba(139,148,158,0.8)' }}>
                {symbol} · {graphLabel} · {period}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-1.5">
            <button
              onClick={onRegenerate}
              disabled={loading}
              className="p-1.5 rounded-lg transition-all"
              style={{ border: '1px solid rgba(255,255,255,0.1)', color: '#8b949e' }}
              title="Regenerate insights"
            >
              <RefreshCw size={13} style={loading ? { animation: 'spin 1s linear infinite' } : {}} />
            </button>
            <button
              onClick={onClose}
              className="p-1.5 rounded-lg transition-all"
              style={{ border: '1px solid rgba(255,255,255,0.1)', color: '#8b949e' }}
              title="Close"
            >
              <X size={13} />
            </button>
          </div>
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto px-5 py-5 space-y-5">

          {/* Loading */}
          {loading && (
            <div className="flex flex-col items-center justify-center h-64 gap-4">
              <div className="relative w-12 h-12">
                <div className="absolute inset-0 rounded-full"
                  style={{ border: '2px solid rgba(255,255,255,0.08)' }} />
                <div className="absolute inset-0 rounded-full"
                  style={{
                    border: '2px solid transparent',
                    borderTopColor: '#06b6d4',
                    borderRightColor: '#7c5cd8',
                    animation: 'spin 0.9s linear infinite',
                  }} />
              </div>
              <p className="text-sm" style={{ color: '#8b949e' }}>Analysing with Gemini…</p>
            </div>
          )}

          {/* Error */}
          {!loading && error && (
            <div className="rounded-xl p-4"
              style={{ background: 'rgba(255,51,102,0.08)', border: '1px solid rgba(255,51,102,0.25)' }}>
              <div className="flex items-center gap-2 mb-2" style={{ color: '#ff3366' }}>
                <AlertCircle size={15} />
                <span className="font-semibold text-sm">Analysis failed</span>
              </div>
              <p className="text-xs leading-relaxed mb-3" style={{ color: 'rgba(255,100,130,0.8)' }}>{error}</p>
              <button
                onClick={onRegenerate}
                className="text-xs px-3 py-1.5 rounded-lg transition-all"
                style={{
                  background: 'rgba(255,51,102,0.1)',
                  border: '1px solid rgba(255,51,102,0.3)',
                  color: '#ff6680',
                }}
              >
                Try again
              </button>
            </div>
          )}

          {/* Insight content */}
          {!loading && !error && insight && (
            <>
              <Section title="Summary">
                <p className="text-sm leading-relaxed" style={{ color: 'rgba(255,255,255,0.85)' }}>
                  {insight.summary}
                </p>
              </Section>

              {insight.key_observations?.length > 0 && (
                <Section title="Key Observations">
                  <ul className="space-y-2">
                    {insight.key_observations.map((obs, i) => (
                      <li key={i} className="flex items-start gap-2 text-sm leading-relaxed"
                        style={{ color: 'rgba(255,255,255,0.8)' }}>
                        <ChevronRight size={12} style={{ color: '#06b6d4', marginTop: 3, flexShrink: 0 }} />
                        <span>{obs}</span>
                      </li>
                    ))}
                  </ul>
                </Section>
              )}

              {insight.trend_interpretation && (
                <Section title="Trend Interpretation">
                  <p className="text-sm leading-relaxed" style={{ color: 'rgba(255,255,255,0.85)' }}>
                    {insight.trend_interpretation}
                  </p>
                </Section>
              )}

              {insight.highlights && Object.keys(insight.highlights).length > 0 && (
                <Section title="Highlights">
                  <div className="space-y-2.5">
                    {Object.entries(insight.highlights).map(([key, val]) => (
                      <div key={key} className="rounded-xl p-3"
                        style={{ background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.07)' }}>
                        <p className="text-xs uppercase tracking-wider mb-1"
                          style={{ color: 'rgba(139,148,158,0.7)' }}>
                          {key.replace(/_/g, ' ')}
                        </p>
                        <p className="text-xs leading-relaxed" style={{ color: 'rgba(255,255,255,0.8)' }}>{val}</p>
                      </div>
                    ))}
                  </div>
                </Section>
              )}

              {insight.risk_note && (
                <div className="rounded-xl p-3"
                  style={{ background: 'rgba(251,191,36,0.07)', border: '1px solid rgba(251,191,36,0.2)' }}>
                  <p className="text-xs leading-relaxed" style={{ color: 'rgba(251,191,36,0.85)' }}>
                    <span className="font-semibold">⚠ Note: </span>{insight.risk_note}
                  </p>
                </div>
              )}

              <p className="text-xs leading-relaxed pb-2" style={{ color: 'rgba(139,148,158,0.4)' }}>
                AI-generated from actual chart data via Google Gemini. Historical analysis only —
                not financial advice or future return predictions.
              </p>
            </>
          )}
        </div>
      </div>

      <style>{`
        @keyframes btSlideIn {
          from { transform: translateX(100%); opacity: 0; }
          to   { transform: translateX(0);    opacity: 1; }
        }
        @keyframes spin {
          from { transform: rotate(0deg); }
          to   { transform: rotate(360deg); }
        }
      `}</style>
    </>
  );
};

// ─── Public AIInsightsButton ──────────────────────────────────────────────────

export const AIInsightsButton: React.FC<AIInsightsButtonProps> = ({
  module, graph, symbol, company, period, chartData,
}) => {
  const [open, setOpen]       = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError]     = useState('');
  const [insight, setInsight] = useState<GraphInsightResponse | null>(null);
  const inFlight              = useRef(false);
  const lastKey               = useRef('');

  const currentKey = cacheKey(symbol, graph, period);

  // Invalidate cache when symbol/period changes
  useEffect(() => {
    if (lastKey.current && lastKey.current !== currentKey) {
      setInsight(null);
      setError('');
    }
  }, [currentKey]);

  const fetchInsight = useCallback(async () => {
    if (inFlight.current) return;
    if (!chartData) { setError('Chart data not yet available.'); return; }
    inFlight.current = true;
    setLoading(true);
    setError('');
    lastKey.current = currentKey;
    try {
      const result = await getGraphInsights({
        module,
        graph,
        symbol,
        company: company || symbol,
        period,
        chart_data: chartData as Record<string, unknown>,
      });
      setInsight(result);
    } catch (e: any) {
      setError(e.message || 'Failed to generate insights.');
    } finally {
      setLoading(false);
      inFlight.current = false;
    }
  }, [module, graph, symbol, company, period, chartData, currentKey]);

  const handleClick = () => {
    setOpen(true);
    if (!insight || lastKey.current !== currentKey) {
      fetchInsight();
    }
  };

  const handleRegenerate = () => {
    setInsight(null);
    fetchInsight();
  };

  const isDisabled = !chartData;

  return (
    <>
      <button
        onClick={handleClick}
        disabled={isDisabled}
        title="Generate AI insights for this chart"
        style={{
          display: 'inline-flex',
          alignItems: 'center',
          gap: 5,
          padding: '4px 10px',
          borderRadius: 8,
          fontSize: 11,
          fontWeight: 600,
          lineHeight: '1.4',
          cursor: isDisabled ? 'not-allowed' : 'pointer',
          opacity: isDisabled ? 0.35 : 1,
          border: '1px solid rgba(6,182,212,0.4)',
          color: '#06b6d4',
          background: 'linear-gradient(135deg, rgba(6,182,212,0.1) 0%, rgba(124,92,216,0.1) 100%)',
          transition: 'all 0.15s ease',
          whiteSpace: 'nowrap',
          flexShrink: 0,
        }}
        onMouseEnter={e => {
          if (!isDisabled) {
            (e.currentTarget as HTMLButtonElement).style.background =
              'linear-gradient(135deg, rgba(6,182,212,0.2) 0%, rgba(124,92,216,0.2) 100%)';
            (e.currentTarget as HTMLButtonElement).style.borderColor = 'rgba(6,182,212,0.7)';
          }
        }}
        onMouseLeave={e => {
          (e.currentTarget as HTMLButtonElement).style.background =
            'linear-gradient(135deg, rgba(6,182,212,0.1) 0%, rgba(124,92,216,0.1) 100%)';
          (e.currentTarget as HTMLButtonElement).style.borderColor = 'rgba(6,182,212,0.4)';
        }}
      >
        <Sparkles size={11} />
        AI Insights
      </button>

      <InsightsDrawer
        open={open}
        onClose={() => setOpen(false)}
        onRegenerate={handleRegenerate}
        loading={loading}
        error={error}
        insight={insight}
        graphLabel={GRAPH_LABELS[graph] ?? graph}
        symbol={symbol}
        period={period}
      />
    </>
  );
};

export default AIInsightsButton;
