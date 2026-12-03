/**
 * analysis/RiskReturnPanel.tsx
 * Module 2 – Risk & Return Analysis
 */
import React, { useEffect, useState, useCallback } from 'react';
import {
  AreaChart, Area, BarChart, Bar, ScatterChart, Scatter,
  XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer,
  ReferenceLine, Cell
} from 'recharts';
import { Scale } from 'lucide-react';
import { getAnalysisRiskReturn } from '../../services/api';
import type { Period } from './AnalysisShared';
import {
  PeriodBar, Loading, ErrorBanner, MetricCard,
  PanelHeader, ChartTooltip, NoData, SubTitle
} from './AnalysisShared';
import { AIInsightsButton } from './InsightsPanel';

const COLORS = ['#00ff88', '#3b82d4', '#7c5cd8', '#fbbf24', '#f97316'];

const RiskReturnPanel: React.FC<{ symbol: string; onBack: () => void }> = ({ symbol, onBack }) => {
  const [period, setPeriod]   = useState<Period>('1Y');
  const [data, setData]       = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError]     = useState('');

  const load = useCallback(async (sym: string, p: Period) => {
    setLoading(true);
    setError('');
    try {
      const d = await getAnalysisRiskReturn(sym, p);
      setData(d);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(symbol, period); }, [symbol, period, load]);

  const currency = symbol.endsWith('.NS') || symbol.endsWith('.BO') ? '₹' : '$';

  // Scatter: single stock point on risk vs return
  const scatterDot = data
    ? [{ symbol, risk: data.ann_volatility_pct, return: data.ann_return_pct }]
    : [];

  return (
    <div className="space-y-6">
      <PanelHeader
        title="Risk & Return Analysis"
        symbol={symbol}
        companyName={data?.company_name}
        icon={<Scale size={22} />}
        onBack={onBack}
        right={<PeriodBar value={period} onChange={setPeriod} />}
      />

      {loading ? <Loading label="Computing risk metrics…" /> : error ? <ErrorBanner message={error} /> : !data ? <NoData /> : (
        <>
          {/* Metric grid */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <MetricCard label="Ann. Return"
              value={`${data.ann_return_pct > 0 ? '+' : ''}${data.ann_return_pct?.toFixed(2)}%`}
              color={data.ann_return_pct >= 0 ? 'green' : 'red'} />
            <MetricCard label="Ann. Volatility"
              value={`${data.ann_volatility_pct?.toFixed(2)}%`}
              color="neutral"
              sub="Risk (realized)" />
            <MetricCard label="Sharpe Ratio"
              value={data.sharpe_ratio?.toFixed(3) ?? '—'}
              color={data.sharpe_ratio >= 1 ? 'green' : data.sharpe_ratio >= 0 ? 'neutral' : 'red'}
              sub="Rf = 6.5% (10yr Gsec)" />
            <MetricCard label="Sortino Ratio"
              value={data.sortino_ratio?.toFixed(3) ?? '—'}
              color={data.sortino_ratio >= 1 ? 'green' : data.sortino_ratio >= 0 ? 'neutral' : 'red'}
              sub="Downside-risk adjusted" />
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <MetricCard label="Beta" value={data.beta?.toFixed(3) ?? '—'} sub={`vs ${data.benchmark}`} />
            <MetricCard label="Alpha (Ann.)"
              value={data.alpha_pct != null ? `${data.alpha_pct > 0 ? '+' : ''}${data.alpha_pct?.toFixed(2)}%` : '—'}
              color={data.alpha_pct > 0 ? 'green' : 'red'} />
            <MetricCard label="Best Day" value={`${data.max_daily_gain_pct?.toFixed(2)}%`} color="green" />
            <MetricCard label="Worst Day" value={`${data.max_daily_loss_pct?.toFixed(2)}%`} color="red" />
          </div>

          {/* Win/loss bar */}
          <div className="bg-white/3 border border-white/10 rounded-2xl p-5">
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
              <h3 style={{ fontSize: 12, fontWeight: 700, color: 'rgba(255,255,255,0.8)', textTransform: 'uppercase', letterSpacing: '0.08em', margin: 0 }}>Risk &amp; Return Overview</h3>
              <AIInsightsButton module="risk_return" graph="risk_return" symbol={symbol} company={data?.company_name} period={period} chartData={data} />
            </div>
            <SubTitle>Positive vs Negative Days</SubTitle>
            <div className="flex items-center gap-3 mt-2">
              <div className="flex-1 h-6 rounded-full overflow-hidden flex">
                <div
                  className="bg-bullish/70 flex items-center justify-center text-xs font-bold text-black"
                  style={{ width: `${100 * data.positive_days / (data.positive_days + data.negative_days)}%` }}
                >
                  {data.positive_days}+
                </div>
                <div
                  className="bg-bearish/70 flex items-center justify-center text-xs font-bold text-white"
                  style={{ width: `${100 * data.negative_days / (data.positive_days + data.negative_days)}%` }}
                >
                  {data.negative_days}−
                </div>
              </div>
            </div>
          </div>

          {/* Cumulative returns */}
          <div className="bg-white/3 border border-white/10 rounded-2xl p-5">
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
              <h3 style={{ fontSize: 12, fontWeight: 700, color: 'rgba(255,255,255,0.8)', textTransform: 'uppercase', letterSpacing: '0.08em', margin: 0 }}>Cumulative Return</h3>
              <AIInsightsButton module="risk_return" graph="cumulative_return" symbol={symbol} company={data?.company_name} period={period} chartData={data} />
            </div>
            {!data.cum_return_series?.length ? <NoData /> : (
              <ResponsiveContainer width="100%" height={260}>
                <AreaChart data={data.cum_return_series} margin={{ top: 4, right: 8, left: 8, bottom: 0 }}>
                  <defs>
                    <linearGradient id="cumGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%"  stopColor="#3b82d4" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#3b82d4" stopOpacity={0}   />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#ffffff0a" />
                  <XAxis dataKey="date" tick={{ fill: '#8b949e', fontSize: 10 }} interval="preserveStartEnd" tickLine={false} axisLine={false} />
                  <YAxis tick={{ fill: '#8b949e', fontSize: 10 }} tickLine={false} axisLine={false} tickFormatter={v => `${v.toFixed(0)}%`} width={50} />
                  <Tooltip content={<ChartTooltip formatter={(_, v) => `${v.toFixed(2)}%`} />} />
                  <ReferenceLine y={0} stroke="#ffffff30" strokeDasharray="4 4" />
                  <Area type="monotone" dataKey="cum_return_pct" name="Cum. Return" stroke="#3b82d4" fill="url(#cumGrad)" strokeWidth={2} dot={false} />
                </AreaChart>
              </ResponsiveContainer>
            )}
          </div>

          {/* Rolling 30d returns */}
          <div className="bg-white/3 border border-white/10 rounded-2xl p-5">
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
              <h3 style={{ fontSize: 12, fontWeight: 700, color: 'rgba(255,255,255,0.8)', textTransform: 'uppercase', letterSpacing: '0.08em', margin: 0 }}>Rolling 30-Day Return</h3>
              <AIInsightsButton module="risk_return" graph="rolling_return" symbol={symbol} company={data?.company_name} period={period} chartData={data} />
            </div>
            {!data.rolling_30d_series?.length ? <NoData /> : (
              <ResponsiveContainer width="100%" height={200}>
                <AreaChart data={data.rolling_30d_series} margin={{ top: 4, right: 8, left: 8, bottom: 0 }}>
                  <defs>
                    <linearGradient id="rollGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%"  stopColor="#7c5cd8" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#7c5cd8" stopOpacity={0}   />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#ffffff0a" />
                  <XAxis dataKey="date" tick={{ fill: '#8b949e', fontSize: 10 }} interval="preserveStartEnd" tickLine={false} axisLine={false} />
                  <YAxis tick={{ fill: '#8b949e', fontSize: 10 }} tickLine={false} axisLine={false} tickFormatter={v => `${v.toFixed(0)}%`} width={50} />
                  <Tooltip content={<ChartTooltip formatter={(_, v) => `${v.toFixed(2)}%`} />} />
                  <ReferenceLine y={0} stroke="#ffffff30" strokeDasharray="4 4" />
                  <Area type="monotone" dataKey="rolling_30d_return_pct" name="30d Return" stroke="#7c5cd8" fill="url(#rollGrad)" strokeWidth={2} dot={false} />
                </AreaChart>
              </ResponsiveContainer>
            )}
          </div>

          {/* Returns distribution */}
          <div className="bg-white/3 border border-white/10 rounded-2xl p-5">
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
              <h3 style={{ fontSize: 12, fontWeight: 700, color: 'rgba(255,255,255,0.8)', textTransform: 'uppercase', letterSpacing: '0.08em', margin: 0 }}>Daily Returns Distribution</h3>
              <AIInsightsButton module="risk_return" graph="returns_distribution" symbol={symbol} company={data?.company_name} period={period} chartData={data} />
            </div>
            {!data.returns_distribution?.length ? <NoData /> : (
              <ResponsiveContainer width="100%" height={200}>
                <BarChart data={data.returns_distribution} margin={{ top: 4, right: 8, left: 8, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#ffffff0a" />
                  <XAxis dataKey="return_pct" tick={{ fill: '#8b949e', fontSize: 9 }} tickFormatter={v => `${Number(v).toFixed(1)}%`} interval="preserveStartEnd" tickLine={false} axisLine={false} />
                  <YAxis tick={{ fill: '#8b949e', fontSize: 10 }} tickLine={false} axisLine={false} width={30} />
                  <Tooltip content={<ChartTooltip formatter={(_, v) => `${v} days`} />} />
                  <ReferenceLine x={0} stroke="#ffffff30" />
                  <Bar dataKey="count" name="Days">
                    {data.returns_distribution.map((entry: any, index: number) => (
                      <Cell key={index} fill={entry.return_pct >= 0 ? '#00ff8880' : '#ff336680'} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>

          {/* Methodology note */}
          <div className="text-xs text-neutral/60 space-y-1">
            <p>• <strong>Sharpe Ratio</strong>: (Ann. Return − Risk-Free Rate) / Ann. Volatility. Risk-free rate = 6.5% (India 10yr G-sec proxy).</p>
            <p>• <strong>Sortino Ratio</strong>: Uses only downside deviation in denominator.</p>
            <p>• <strong>Beta / Alpha</strong>: OLS regression vs {data.benchmark}. Alpha is annualised excess return over benchmark-adjusted expectation.</p>
            <p>• Annualisation assumes 252 trading days per year.</p>
          </div>
        </>
      )}
    </div>
  );
};

export default RiskReturnPanel;
