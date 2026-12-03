/**
 * analysis/VolatilityPanel.tsx
 * Module 5 – Volatility Analysis
 */
import React, { useEffect, useState, useCallback } from 'react';
import {
  AreaChart, Area, BarChart, Bar, LineChart, Line, ScatterChart, Scatter,
  XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer,
  ReferenceLine, Cell
} from 'recharts';
import { Activity } from 'lucide-react';
import { getAnalysisVolatility } from '../../services/api';
import type { Period } from './AnalysisShared';
import {
  PeriodBar, Loading, ErrorBanner, MetricCard,
  PanelHeader, ChartTooltip, NoData
} from './AnalysisShared';
import { AIInsightsButton } from './InsightsPanel';

type VolWindow = 20 | 30 | 60;

const VolatilityPanel: React.FC<{ symbol: string; onBack: () => void }> = ({ symbol, onBack }) => {
  const [period, setPeriod]     = useState<Period>('1Y');
  const [window_, setWindow]    = useState<VolWindow>(20);
  const [data, setData]         = useState<any>(null);
  const [loading, setLoading]   = useState(true);
  const [error, setError]       = useState('');

  const load = useCallback(async (sym: string, p: Period) => {
    setLoading(true);
    setError('');
    try {
      const d = await getAnalysisVolatility(sym, p);
      setData(d);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(symbol, period); }, [symbol, period, load]);

  const currency = symbol.endsWith('.NS') || symbol.endsWith('.BO') ? '₹' : '$';

  // Pick the correct rolling series based on selected window
  const rollingKey = `rolling_vol_${window_}` as const;
  const rollingSeries: any[] = data?.[rollingKey] || [];

  // Thin large series
  const displayRolling = rollingSeries.length > 500
    ? rollingSeries.filter((_: any, i: number) => i % Math.ceil(rollingSeries.length / 400) === 0)
    : rollingSeries;

  const dailyRets: any[] = data?.daily_returns_pct || [];
  const displayRets = dailyRets.length > 500
    ? dailyRets.filter((_: any, i: number) => i % Math.ceil(dailyRets.length / 400) === 0)
    : dailyRets;

  // Price vs vol series
  const priceVsVol: any[] = data?.price_vs_vol || [];
  const displayPvV = priceVsVol.length > 500
    ? priceVsVol.filter((_: any, i: number) => i % Math.ceil(priceVsVol.length / 400) === 0)
    : priceVsVol;

  return (
    <div className="space-y-6">
      <PanelHeader
        title="Volatility Analysis"
        symbol={symbol}
        icon={<Activity size={22} />}
        onBack={onBack}
        right={<PeriodBar value={period} onChange={setPeriod} />}
      />

      {loading ? <Loading label="Computing volatility…" /> : error ? <ErrorBanner message={error} /> : !data ? <NoData /> : (
        <>
          {/* KPI strip */}
          <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
            <MetricCard label="20-Day Ann. Vol"
              value={data.ann_vol_20d_pct != null ? `${data.ann_vol_20d_pct?.toFixed(2)}%` : '—'}
              color="blue"
              sub="Realized (last 20 trading days)" />
            <MetricCard label="Full-Period Ann. Vol"
              value={data.ann_vol_full_pct != null ? `${data.ann_vol_full_pct?.toFixed(2)}%` : '—'}
              color="neutral"
              sub={`${data.start_date} → ${data.end_date}`} />
            <MetricCard label="Highest Vol Period"
              value={data.max_vol_period ? `${data.max_vol_period.vol_pct?.toFixed(2)}%` : '—'}
              color="red"
              sub={data.max_vol_period?.date ?? ''} />
          </div>

          {/* Rolling window selector */}
          <div className="bg-white/3 border border-white/10 rounded-2xl p-5">
            <div className="flex items-center justify-between mb-4">
              <h3 style={{ fontSize: 12, fontWeight: 700, color: 'rgba(255,255,255,0.8)', textTransform: 'uppercase', letterSpacing: '0.08em', margin: 0 }}>Rolling Volatility (Annualised)</h3>
              <div className="flex items-center gap-2">
                <AIInsightsButton module="volatility" graph="volatility" symbol={symbol} company={data?.company_name} period={period} chartData={data ? { ...data, window: window_ } : null} />
                {([20, 30, 60] as VolWindow[]).map(w => (
                  <button key={w} onClick={() => setWindow(w)}
                    className={`px-3 py-1 text-xs font-bold rounded-lg border transition-all ${window_ === w ? 'bg-accent/20 border-accent/40 text-accent' : 'border-white/10 text-neutral hover:text-white'}`}>
                    {w}D
                  </button>
                ))}
              </div>
            </div>
            {!displayRolling.length ? <NoData /> : (
              <ResponsiveContainer width="100%" height={260}>
                <AreaChart data={displayRolling} margin={{ top: 4, right: 8, left: 8, bottom: 0 }}>
                  <defs>
                    <linearGradient id="volGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%"  stopColor="#3b82d4" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#3b82d4" stopOpacity={0}   />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#ffffff0a" />
                  <XAxis dataKey="date" tick={{ fill: '#8b949e', fontSize: 10 }} interval="preserveStartEnd" tickLine={false} axisLine={false} />
                  <YAxis tick={{ fill: '#8b949e', fontSize: 10 }} tickLine={false} axisLine={false} tickFormatter={v => `${v.toFixed(0)}%`} width={45} />
                  <Tooltip content={<ChartTooltip formatter={(_, v) => `${v.toFixed(2)}%`} />} />
                  <Area type="monotone" dataKey="vol_pct" name={`${window_}D Vol`} stroke="#3b82d4" fill="url(#volGrad)" strokeWidth={2} dot={false} />
                </AreaChart>
              </ResponsiveContainer>
            )}
          </div>

          {/* Daily returns bar chart */}
          <div className="bg-white/3 border border-white/10 rounded-2xl p-5">
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
              <h3 style={{ fontSize: 12, fontWeight: 700, color: 'rgba(255,255,255,0.8)', textTransform: 'uppercase', letterSpacing: '0.08em', margin: 0 }}>Daily Price Fluctuations (%)</h3>
              <AIInsightsButton module="volatility" graph="volatility" symbol={symbol} company={data?.company_name} period={period} chartData={data ? { ...data, window: window_ } : null} />
            </div>
            {!displayRets.length ? <NoData /> : (
              <ResponsiveContainer width="100%" height={200}>
                <BarChart data={displayRets} margin={{ top: 4, right: 8, left: 8, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#ffffff0a" />
                  <XAxis dataKey="date" tick={{ fill: '#8b949e', fontSize: 9 }} interval="preserveStartEnd" tickLine={false} axisLine={false} />
                  <YAxis tick={{ fill: '#8b949e', fontSize: 10 }} tickLine={false} axisLine={false} width={40} />
                  <Tooltip content={<ChartTooltip formatter={(_, v) => `${v.toFixed(2)}%`} />} />
                  <ReferenceLine y={0} stroke="#ffffff20" />
                  <Bar dataKey="return_pct" name="Daily Return %">
                    {displayRets.map((entry: any, index: number) => (
                      <Cell key={index} fill={entry.return_pct >= 0 ? '#00ff8880' : '#ff336680'} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>

          {/* Price vs rolling vol dual-axis chart */}
          {displayPvV.length > 0 && (
            <div className="bg-white/3 border border-white/10 rounded-2xl p-5">
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
                <h3 style={{ fontSize: 12, fontWeight: 700, color: 'rgba(255,255,255,0.8)', textTransform: 'uppercase', letterSpacing: '0.08em', margin: 0 }}>Price vs 20-Day Rolling Volatility</h3>
                <AIInsightsButton module="volatility" graph="volatility" symbol={symbol} company={data?.company_name} period={period} chartData={data ? { ...data, window: 20 } : null} />
              </div>
              <ResponsiveContainer width="100%" height={260}>
                <LineChart data={displayPvV} margin={{ top: 4, right: 48, left: 8, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#ffffff0a" />
                  <XAxis dataKey="date" tick={{ fill: '#8b949e', fontSize: 10 }} interval="preserveStartEnd" tickLine={false} axisLine={false} />
                  <YAxis yAxisId="price" tick={{ fill: '#8b949e', fontSize: 10 }} tickLine={false} axisLine={false} tickFormatter={v => `${currency}${v.toFixed(0)}`} domain={['auto', 'auto']} width={64} />
                  <YAxis yAxisId="vol" orientation="right" tick={{ fill: '#8b949e', fontSize: 10 }} tickLine={false} axisLine={false} tickFormatter={v => `${v.toFixed(0)}%`} width={45} />
                  <Tooltip content={<ChartTooltip formatter={(n, v) => n === 'Price' ? `${currency}${v.toFixed(2)}` : `${v.toFixed(2)}%`} />} />
                  <Line yAxisId="price" type="monotone" dataKey="close" name="Price" stroke="#3b82d4" strokeWidth={2} dot={false} />
                  <Line yAxisId="vol"   type="monotone" dataKey="vol_pct" name="20D Vol" stroke="#fbbf24" strokeWidth={1.5} dot={false} strokeDasharray="4 2" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}

          {/* Distribution of daily returns */}
          {dailyRets.length > 10 && (() => {
            // Build histogram
            const vals = dailyRets.map((r: any) => r.return_pct);
            const mn = Math.min(...vals), mx = Math.max(...vals);
            const bs = (mx - mn) / 25 || 0.5;
            const buckets: Record<number, number> = {};
            vals.forEach(v => {
              const b = Math.round((mn + Math.floor((v - mn) / bs) * bs) * 100) / 100;
              buckets[b] = (buckets[b] || 0) + 1;
            });
            const histData = Object.entries(buckets)
              .map(([k, v]) => ({ return_pct: parseFloat(k), count: v }))
              .sort((a, b) => a.return_pct - b.return_pct);
            return (
              <div className="bg-white/3 border border-white/10 rounded-2xl p-5">
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
                  <h3 style={{ fontSize: 12, fontWeight: 700, color: 'rgba(255,255,255,0.8)', textTransform: 'uppercase', letterSpacing: '0.08em', margin: 0 }}>Returns Distribution</h3>
                  <AIInsightsButton module="volatility" graph="volatility" symbol={symbol} company={data?.company_name} period={period} chartData={data ? { ...data, window: window_ } : null} />
                </div>
                <ResponsiveContainer width="100%" height={200}>
                  <BarChart data={histData} margin={{ top: 4, right: 8, left: 8, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#ffffff0a" />
                    <XAxis dataKey="return_pct" tick={{ fill: '#8b949e', fontSize: 9 }} tickFormatter={v => `${Number(v).toFixed(1)}%`} interval="preserveStartEnd" tickLine={false} axisLine={false} />
                    <YAxis tick={{ fill: '#8b949e', fontSize: 10 }} tickLine={false} axisLine={false} width={30} />
                    <Tooltip content={<ChartTooltip formatter={(_, v) => `${v} days`} />} />
                    <ReferenceLine x={0} stroke="#ffffff30" />
                    <Bar dataKey="count" name="Days">
                      {histData.map((entry, i) => (
                        <Cell key={i} fill={entry.return_pct >= 0 ? '#00ff8870' : '#ff336670'} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            );
          })()}

          <div className="text-xs text-neutral/60 space-y-1">
            <p>• <strong>Realized volatility</strong>: Standard deviation of daily returns, annualised assuming 252 trading days.</p>
            <p>• <strong>Implied volatility</strong> (from options market) is <em>not</em> available here — this platform does not have options data.</p>
            <p>• Rolling volatility uses a {window_}-trading-day window and is recomputed daily.</p>
          </div>
        </>
      )}
    </div>
  );
};

export default VolatilityPanel;
