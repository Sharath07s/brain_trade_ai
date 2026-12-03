/**
 * analysis/DrawdownPanel.tsx
 * Module 4 – Drawdown Analysis
 */
import React, { useEffect, useState, useCallback } from 'react';
import {
  AreaChart, Area, BarChart, Bar,
  XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer,
  ReferenceLine
} from 'recharts';
import { TrendingDown } from 'lucide-react';
import { getAnalysisDrawdown } from '../../services/api';
import type { Period } from './AnalysisShared';
import {
  PeriodBar, Loading, ErrorBanner, MetricCard,
  PanelHeader, ChartTooltip, NoData, SubTitle
} from './AnalysisShared';
import { AIInsightsButton } from './InsightsPanel';

const DrawdownPanel: React.FC<{ symbol: string; onBack: () => void }> = ({ symbol, onBack }) => {
  const [period, setPeriod]   = useState<Period>('3Y');
  const [data, setData]       = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError]     = useState('');

  const load = useCallback(async (sym: string, p: Period) => {
    setLoading(true);
    setError('');
    try {
      const d = await getAnalysisDrawdown(sym, p);
      setData(d);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(symbol, period); }, [symbol, period, load]);

  const currency = symbol.endsWith('.NS') || symbol.endsWith('.BO') ? '₹' : '$';

  // Thin the drawdown series for large datasets
  const rawSeries: any[] = data?.drawdown_series || [];
  const displaySeries = rawSeries.length > 600
    ? rawSeries.filter((_: any, i: number) => i % Math.ceil(rawSeries.length / 400) === 0)
    : rawSeries;

  return (
    <div className="space-y-6">
      <PanelHeader
        title="Drawdown Analysis"
        symbol={symbol}
        icon={<TrendingDown size={22} />}
        onBack={onBack}
        right={<PeriodBar value={period} onChange={setPeriod} options={['3M','6M','1Y','3Y','5Y','ALL']} />}
      />

      {loading ? <Loading label="Computing drawdowns…" /> : error ? <ErrorBanner message={error} /> : !data ? <NoData /> : (
        <>
          {/* KPI strip */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <MetricCard label="Max Drawdown"
              value={`${data.max_drawdown_pct?.toFixed(2)}%`}
              color="red"
              sub="Worst peak-to-trough loss" />
            <MetricCard label="Current Drawdown"
              value={`${data.current_drawdown_pct?.toFixed(2)}%`}
              color={data.current_drawdown_pct < -5 ? 'red' : 'neutral'}
              sub={`From ${currency}${data.current_peak?.toFixed(2)} peak`} />
            <MetricCard label="Current Price"
              value={`${currency}${data.current_price?.toFixed(2)}`}
              color="blue" />
            <MetricCard label="Drawdown Periods"
              value={data.drawdown_periods?.length ?? 0}
              sub="Identified recovery cycles" />
          </div>

          {/* Underwater chart */}
          <div className="bg-white/3 border border-white/10 rounded-2xl p-5">
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 4 }}>
              <h3 style={{ fontSize: 12, fontWeight: 700, color: 'rgba(255,255,255,0.8)', textTransform: 'uppercase', letterSpacing: '0.08em', margin: 0 }}>Underwater Drawdown Chart</h3>
              <AIInsightsButton module="drawdown" graph="drawdown" symbol={symbol} company={data?.company_name} period={period} chartData={data} />
            </div>
            <p className="text-xs text-neutral/70 mb-3">
              Values below 0% show how far the price was below its previous all-time high.
              Formula: (Price / Running Peak) − 1
            </p>
            {!displaySeries.length ? <NoData /> : (
              <ResponsiveContainer width="100%" height={260}>
                <AreaChart data={displaySeries} margin={{ top: 4, right: 8, left: 8, bottom: 0 }}>
                  <defs>
                    <linearGradient id="ddGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%"  stopColor="#ff3366" stopOpacity={0.4} />
                      <stop offset="95%" stopColor="#ff3366" stopOpacity={0.05} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#ffffff0a" />
                  <XAxis dataKey="date" tick={{ fill: '#8b949e', fontSize: 10 }} interval="preserveStartEnd" tickLine={false} axisLine={false} />
                  <YAxis tick={{ fill: '#8b949e', fontSize: 10 }} tickLine={false} axisLine={false} tickFormatter={v => `${v.toFixed(0)}%`} width={50} />
                  <Tooltip content={<ChartTooltip formatter={(_, v) => `${v.toFixed(2)}%`} />} />
                  <ReferenceLine y={0} stroke="#ffffff30" strokeDasharray="4 4" />
                  <Area type="monotone" dataKey="drawdown_pct" name="Drawdown"
                    stroke="#ff3366" fill="url(#ddGrad)" strokeWidth={2} dot={false} />
                </AreaChart>
              </ResponsiveContainer>
            )}
          </div>

          {/* Price with running peak overlay */}
          <div className="bg-white/3 border border-white/10 rounded-2xl p-5">
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
              <h3 style={{ fontSize: 12, fontWeight: 700, color: 'rgba(255,255,255,0.8)', textTransform: 'uppercase', letterSpacing: '0.08em', margin: 0 }}>Price vs Running Peak</h3>
              <AIInsightsButton module="drawdown" graph="drawdown" symbol={symbol} company={data?.company_name} period={period} chartData={data} />
            </div>
            {!displaySeries.length ? <NoData /> : (
              <ResponsiveContainer width="100%" height={240}>
                <AreaChart data={displaySeries} margin={{ top: 4, right: 8, left: 8, bottom: 0 }}>
                  <defs>
                    <linearGradient id="priceGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%"  stopColor="#3b82d4" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#3b82d4" stopOpacity={0}   />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#ffffff0a" />
                  <XAxis dataKey="date" tick={{ fill: '#8b949e', fontSize: 10 }} interval="preserveStartEnd" tickLine={false} axisLine={false} />
                  <YAxis tick={{ fill: '#8b949e', fontSize: 10 }} tickLine={false} axisLine={false} tickFormatter={v => `${currency}${v.toFixed(0)}`} domain={['auto', 'auto']} width={64} />
                  <Tooltip content={<ChartTooltip formatter={(_, v) => `${currency}${v.toFixed(2)}`} />} />
                  <Area type="monotone" dataKey="peak"  name="Running Peak" stroke="#ffffff30" fill="none" strokeWidth={1.5} strokeDasharray="4 4" dot={false} />
                  <Area type="monotone" dataKey="close" name="Price" stroke="#3b82d4" fill="url(#priceGrad)" strokeWidth={2} dot={false} />
                </AreaChart>
              </ResponsiveContainer>
            )}
          </div>

          {/* Top drawdown periods table */}
          {data.drawdown_periods?.length > 0 && (
            <div className="bg-white/3 border border-white/10 rounded-2xl p-5 overflow-x-auto">
              <SubTitle>Largest Drawdown Periods</SubTitle>
              <table className="w-full text-sm border-collapse">
                <thead>
                  <tr className="text-neutral border-b border-white/5 text-xs uppercase tracking-wider">
                    <th className="text-left py-2 pr-3">Peak Date</th>
                    <th className="text-left py-2 pr-3">Trough Date</th>
                    <th className="text-left py-2 pr-3">Recovery Date</th>
                    <th className="text-right py-2 pr-3">Drawdown</th>
                    <th className="text-right py-2 pr-3">Duration</th>
                    <th className="text-right py-2">Recovery</th>
                  </tr>
                </thead>
                <tbody>
                  {data.drawdown_periods.map((dd: any, i: number) => (
                    <tr key={i} className="border-b border-white/5 hover:bg-white/3">
                      <td className="py-2 pr-3 text-neutral text-xs">{dd.peak_date}</td>
                      <td className="py-2 pr-3 text-neutral text-xs">{dd.trough_date}</td>
                      <td className="py-2 pr-3 text-neutral text-xs">{dd.recovery_date}</td>
                      <td className="py-2 pr-3 text-right text-bearish font-semibold">{dd.drawdown_pct?.toFixed(2)}%</td>
                      <td className="py-2 pr-3 text-right text-white">{dd.duration_days}d</td>
                      <td className="py-2 text-right text-neutral">{dd.recovery_days}d</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* Bar chart of top drawdowns */}
          {data.drawdown_periods?.length > 0 && (
            <div className="bg-white/3 border border-white/10 rounded-2xl p-5">
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
                <h3 style={{ fontSize: 12, fontWeight: 700, color: 'rgba(255,255,255,0.8)', textTransform: 'uppercase', letterSpacing: '0.08em', margin: 0 }}>Drawdown Severity (Top 10)</h3>
                <AIInsightsButton module="drawdown" graph="drawdown" symbol={symbol} company={data?.company_name} period={period} chartData={data} />
              </div>
              <ResponsiveContainer width="100%" height={200}>
                <BarChart
                  data={[...data.drawdown_periods].sort((a: any, b: any) => a.drawdown_pct - b.drawdown_pct).slice(0, 10)}
                  layout="vertical"
                  margin={{ top: 4, right: 32, left: 72, bottom: 0 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#ffffff0a" />
                  <XAxis type="number" tick={{ fill: '#8b949e', fontSize: 9 }} tickFormatter={v => `${v.toFixed(0)}%`} tickLine={false} axisLine={false} />
                  <YAxis type="category" dataKey="trough_date" tick={{ fill: '#8b949e', fontSize: 9 }} tickLine={false} axisLine={false} width={70} />
                  <Tooltip content={<ChartTooltip formatter={(_, v) => `${v.toFixed(2)}%`} />} />
                  <Bar dataKey="drawdown_pct" name="Drawdown %" fill="#ff3366" fillOpacity={0.7} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}

          <p className="text-xs text-neutral/60">
            Drawdown = (Price / Running Peak − 1). Maximum Drawdown = minimum of the drawdown series.
            Recovery periods are detected when the drawdown returns within 0.01% of the previous peak.
          </p>
        </>
      )}
    </div>
  );
};

export default DrawdownPanel;
