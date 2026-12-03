/**
 * analysis/HistoricalPerformancePanel.tsx
 * Module 1 – Historical Stock Performance
 */
import React, { useEffect, useState, useCallback } from 'react';
import {
  AreaChart, Area, LineChart, Line, BarChart, Bar,
  XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer,
  ReferenceLine
} from 'recharts';
import { TrendingUp } from 'lucide-react';
import { getAnalysisHistorical } from '../../services/api';
import type { Period } from './AnalysisShared';
import {
  PeriodBar, Loading, ErrorBanner, MetricCard,
  PanelHeader, ChartTooltip, NoData
} from './AnalysisShared';
import { AIInsightsButton } from './InsightsPanel';

type Mode = 'area' | 'candle-simple';

const HistoricalPerformancePanel: React.FC<{ symbol: string; onBack: () => void }> = ({ symbol, onBack }) => {
  const [period, setPeriod]   = useState<Period>('1Y');
  const [mode, setMode]       = useState<Mode>('area');
  const [data, setData]       = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError]     = useState('');

  const load = useCallback(async (sym: string, p: Period) => {
    setLoading(true);
    setError('');
    try {
      const d = await getAnalysisHistorical(sym, p);
      setData(d);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(symbol, period); }, [symbol, period, load]);

  const currency = symbol.endsWith('.NS') || symbol.endsWith('.BO') ? '₹' : '$';
  const isPositive = data ? data.total_return_pct >= 0 : true;
  const lineColor  = isPositive ? '#00ff88' : '#ff3366';

  // Thin daily bars: show weekly bars for ≥ 1Y, daily for shorter periods
  const bars: any[] = data
    ? (period === '1Y' || period === '3Y' || period === '5Y' || period === 'ALL'
        ? data.weekly_bars
        : data.daily_bars)
    : [];

  // Slim the array for large datasets
  const displayBars = bars.length > 500 ? bars.filter((_: any, i: number) => i % Math.ceil(bars.length / 300) === 0) : bars;

  const tickFmt = (d: string) => {
    const dt = new Date(d);
    if (period === '1M' || period === '3M') return dt.toLocaleDateString('en-IN', { day: '2-digit', month: 'short' });
    return dt.toLocaleDateString('en-IN', { month: 'short', year: '2-digit' });
  };

  return (
    <div className="space-y-6">
      <PanelHeader
        title="Historical Stock Performance"
        symbol={symbol}
        companyName={data?.company_name}
        icon={<TrendingUp size={22} />}
        onBack={onBack}
        right={
          <div className="flex flex-col items-end gap-2">
            <PeriodBar value={period} onChange={setPeriod} />
            <div className="flex gap-2">
              {(['area', 'candle-simple'] as Mode[]).map(m => (
                <button key={m} onClick={() => setMode(m)}
                  className={`text-xs px-3 py-1 rounded-lg border transition-all ${mode === m ? 'bg-accent/20 border-accent/40 text-accent' : 'border-white/10 text-neutral hover:text-white'}`}>
                  {m === 'area' ? 'Line' : 'OHLC Bar'}
                </button>
              ))}
            </div>
          </div>
        }
      />

      {loading ? <Loading label="Fetching historical prices…" /> : error ? <ErrorBanner message={error} /> : !data ? <NoData /> : (
        <>
          {/* KPI strip */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <MetricCard label="Period Return"
              value={`${data.total_return_pct > 0 ? '+' : ''}${data.total_return_pct?.toFixed(2)}%`}
              color={data.total_return_pct >= 0 ? 'green' : 'red'}
              sub={`${data.start_date} → ${data.end_date}`} />
            <MetricCard label="Current Price"
              value={`${currency}${data.last_close?.toFixed(2)}`} color="blue" />
            <MetricCard label="Period High"
              value={`${currency}${data.max_price?.toFixed(2)}`} color="green" />
            <MetricCard label="Period Low"
              value={`${currency}${data.min_price?.toFixed(2)}`} color="red" />
          </div>

          {/* Main price chart */}
          <div className="bg-white/3 border border-white/10 rounded-2xl p-5">
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
              <h3 style={{ fontSize: 12, fontWeight: 700, color: 'rgba(255,255,255,0.8)', textTransform: 'uppercase', letterSpacing: '0.08em', margin: 0 }}>Closing Price — {period}</h3>
              <AIInsightsButton module="historical" graph="historical_price" symbol={symbol} company={data?.company_name} period={period} chartData={data} />
            </div>
            {displayBars.length === 0 ? <NoData /> : (
              <ResponsiveContainer width="100%" height={300}>
                {mode === 'area' ? (
                  <AreaChart data={displayBars} margin={{ top: 4, right: 8, left: 8, bottom: 0 }}>
                    <defs>
                      <linearGradient id="histGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%"  stopColor={lineColor} stopOpacity={0.25} />
                        <stop offset="95%" stopColor={lineColor} stopOpacity={0}   />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="#ffffff0a" />
                    <XAxis dataKey="date" tick={{ fill: '#8b949e', fontSize: 10 }} tickFormatter={tickFmt} interval="preserveStartEnd" tickLine={false} axisLine={false} />
                    <YAxis tick={{ fill: '#8b949e', fontSize: 10 }} tickLine={false} axisLine={false} tickFormatter={v => `${currency}${v.toFixed(0)}`} domain={['auto', 'auto']} width={64} />
                    <Tooltip content={<ChartTooltip formatter={(_, v) => `${currency}${v.toFixed(2)}`} />} />
                    <Area type="monotone" dataKey="close" name="Close" stroke={lineColor} fill="url(#histGrad)" strokeWidth={2} dot={false} />
                  </AreaChart>
                ) : (
                  /* Simple OHLC bar chart: high-low as bar, close as dot */
                  <BarChart data={displayBars} margin={{ top: 4, right: 8, left: 8, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#ffffff0a" />
                    <XAxis dataKey="date" tick={{ fill: '#8b949e', fontSize: 10 }} tickFormatter={tickFmt} interval="preserveStartEnd" tickLine={false} axisLine={false} />
                    <YAxis tick={{ fill: '#8b949e', fontSize: 10 }} tickLine={false} axisLine={false} tickFormatter={v => `${currency}${v.toFixed(0)}`} domain={['auto', 'auto']} width={64} />
                    <Tooltip content={<ChartTooltip formatter={(n, v) => n === 'Open' || n === 'Close' || n === 'High' || n === 'Low' ? `${currency}${v.toFixed(2)}` : String(v)} />} />
                    <Bar dataKey="high"  name="High"  fill="#00ff8840" stroke="#00ff88" strokeWidth={1} />
                    <Bar dataKey="low"   name="Low"   fill="#ff336640" stroke="#ff3366" strokeWidth={1} />
                    <Bar dataKey="close" name="Close" fill={lineColor}  />
                  </BarChart>
                )}
              </ResponsiveContainer>
            )}
          </div>

          {/* Daily returns chart */}
          <div className="bg-white/3 border border-white/10 rounded-2xl p-5">
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
              <h3 style={{ fontSize: 12, fontWeight: 700, color: 'rgba(255,255,255,0.8)', textTransform: 'uppercase', letterSpacing: '0.08em', margin: 0 }}>Daily Returns (%)</h3>
              <AIInsightsButton module="historical" graph="daily_returns" symbol={symbol} company={data?.company_name} period={period} chartData={data} />
            </div>
            {!data.daily_returns?.length ? <NoData /> : (
              <ResponsiveContainer width="100%" height={160}>
                <BarChart data={data.daily_returns} margin={{ top: 4, right: 8, left: 8, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#ffffff0a" />
                  <XAxis dataKey="date" tick={{ fill: '#8b949e', fontSize: 9 }} tickFormatter={tickFmt} interval="preserveStartEnd" tickLine={false} axisLine={false} />
                  <YAxis tick={{ fill: '#8b949e', fontSize: 10 }} tickLine={false} axisLine={false} width={40} />
                  <Tooltip content={<ChartTooltip formatter={(_, v) => `${v.toFixed(2)}%`} />} />
                  <ReferenceLine y={0} stroke="#ffffff20" />
                  <Bar dataKey="return_pct" name="Daily Return %"
                    fill="#3b82d4"
                    // colour each bar green/red inline via Cell would need recharts Cell – skip for simplicity
                  />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>

          {/* Volume chart */}
          <div className="bg-white/3 border border-white/10 rounded-2xl p-5">
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
              <h3 style={{ fontSize: 12, fontWeight: 700, color: 'rgba(255,255,255,0.8)', textTransform: 'uppercase', letterSpacing: '0.08em', margin: 0 }}>Volume</h3>
              <AIInsightsButton module="historical" graph="volume" symbol={symbol} company={data?.company_name} period={period} chartData={data} />
            </div>
            <ResponsiveContainer width="100%" height={120}>
              <BarChart data={displayBars} margin={{ top: 4, right: 8, left: 8, bottom: 0 }}>
                <XAxis dataKey="date" tick={{ fill: '#8b949e', fontSize: 9 }} tickFormatter={tickFmt} interval="preserveStartEnd" tickLine={false} axisLine={false} />
                <YAxis tick={{ fill: '#8b949e', fontSize: 9 }} tickLine={false} axisLine={false} width={56} tickFormatter={v => v >= 1e7 ? `${(v/1e7).toFixed(1)}Cr` : v >= 1e5 ? `${(v/1e5).toFixed(1)}L` : String(v)} />
                <Tooltip content={<ChartTooltip formatter={(_, v) => `${(v/1e5).toFixed(2)}L`} />} />
                <Bar dataKey="volume" name="Volume" fill="#3b82d430" stroke="#3b82d4" strokeWidth={1} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <p className="text-xs text-neutral/60">Historical data sourced from Supabase database. Prices are NSE daily closing prices.</p>
        </>
      )}
    </div>
  );
};

export default HistoricalPerformancePanel;
