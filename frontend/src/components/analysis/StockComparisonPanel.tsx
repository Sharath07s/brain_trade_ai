/**
 * analysis/StockComparisonPanel.tsx
 * Module 3 – Stock Comparisons
 */
import React, { useEffect, useState, useCallback } from 'react';
import {
  LineChart, Line, ScatterChart, Scatter, BarChart, Bar,
  XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer,
  Legend, ReferenceLine, Cell
} from 'recharts';
import { GitCompareArrows, Plus, X } from 'lucide-react';
import { getAnalysisCompare, getDbSymbols } from '../../services/api';
import type { Period } from './AnalysisShared';
import {
  PeriodBar, Loading, ErrorBanner, MetricCard,
  PanelHeader, ChartTooltip, NoData, SubTitle
} from './AnalysisShared';
import { AIInsightsButton } from './InsightsPanel';

const PALETTE = ['#00ff88', '#3b82d4', '#7c5cd8', '#fbbf24', '#f97316', '#06b6d4', '#ec4899', '#a3e635'];
const MAX_STOCKS = 5;

const StockComparisonPanel: React.FC<{ symbol: string; onBack: () => void }> = ({ symbol, onBack }) => {
  const [period, setPeriod]       = useState<Period>('1Y');
  const [symbols, setSymbols]     = useState<string[]>([symbol]);
  const [inputVal, setInputVal]   = useState('');
  const [dbSymbols, setDbSymbols] = useState<string[]>([]);
  const [data, setData]           = useState<any>(null);
  const [loading, setLoading]     = useState(true);
  const [error, setError]         = useState('');

  // Keep primary symbol in list when it changes
  useEffect(() => {
    setSymbols(prev => {
      if (!prev.includes(symbol)) return [symbol, ...prev.filter(s => s !== symbol)].slice(0, MAX_STOCKS);
      return prev;
    });
  }, [symbol]);

  // Load available DB symbols for autocomplete
  useEffect(() => {
    getDbSymbols().then(d => setDbSymbols((d.symbols || []).map((s: any) => s.symbol))).catch(() => {});
  }, []);

  const load = useCallback(async (syms: string[], p: Period) => {
    if (!syms.length) return;
    setLoading(true);
    setError('');
    try {
      const d = await getAnalysisCompare(syms, p);
      setData(d);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(symbols, period); }, [symbols, period, load]);

  const addSymbol = (sym: string) => {
    const upper = sym.trim().toUpperCase();
    if (!upper || symbols.includes(upper) || symbols.length >= MAX_STOCKS) return;
    setSymbols(prev => [...prev, upper]);
    setInputVal('');
  };

  const removeSymbol = (sym: string) => {
    if (sym === symbol) return; // can't remove primary
    setSymbols(prev => prev.filter(s => s !== sym));
  };

  // Build merged normalised series for multi-line chart
  // Each entry: { date, [sym1]: val, [sym2]: val, ... }
  const mergedSeries: any[] = (() => {
    if (!data?.data) return [];
    const symKeys = symbols.filter(s => data.data[s] && !data.data[s].error);
    if (!symKeys.length) return [];

    const dateMap: Record<string, any> = {};
    symKeys.forEach(sym => {
      (data.data[sym]?.norm_series || []).forEach((pt: any) => {
        if (!dateMap[pt.date]) dateMap[pt.date] = { date: pt.date };
        dateMap[pt.date][sym] = pt.value;
      });
    });
    return Object.values(dateMap).sort((a, b) => a.date.localeCompare(b.date));
  })();

  // Summary metrics table
  const summaryRows = data
    ? symbols
        .filter(s => data.data[s] && !data.data[s].error)
        .map((s, i) => ({ ...data.data[s], color: PALETTE[i % PALETTE.length] }))
    : [];

  const suggestions = inputVal.length >= 2
    ? dbSymbols.filter(s => s.includes(inputVal.toUpperCase()) && !symbols.includes(s)).slice(0, 6)
    : [];

  return (
    <div className="space-y-6">
      <PanelHeader
        title="Stock Comparisons"
        symbol={symbol}
        companyName={data?.data?.[symbol]?.company_name}
        icon={<GitCompareArrows size={22} />}
        onBack={onBack}
        right={<PeriodBar value={period} onChange={setPeriod} />}
      />

      {/* Stock selector */}
      <div className="bg-white/3 border border-white/10 rounded-2xl p-4">
        <SubTitle>Comparing Stocks (max {MAX_STOCKS})</SubTitle>
        <div className="flex flex-wrap gap-2 mb-3">
          {symbols.map((s, i) => (
            <div key={s} className="flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold border"
              style={{ borderColor: PALETTE[i % PALETTE.length] + '60', color: PALETTE[i % PALETTE.length], background: PALETTE[i % PALETTE.length] + '15' }}>
              {s}
              {s !== symbol && (
                <button onClick={() => removeSymbol(s)}><X size={12} /></button>
              )}
            </div>
          ))}
        </div>
        {symbols.length < MAX_STOCKS && (
          <div className="relative">
            <div className="flex gap-2">
              <input
                value={inputVal}
                onChange={e => setInputVal(e.target.value)}
                onKeyDown={e => e.key === 'Enter' && addSymbol(inputVal)}
                placeholder="Add symbol (e.g. INFY.NS)"
                className="flex-1 bg-white/5 border border-white/10 rounded-xl px-3 py-2 text-sm text-white placeholder:text-neutral outline-none focus:border-accent/50"
              />
              <button onClick={() => addSymbol(inputVal)}
                className="px-4 py-2 bg-accent/10 hover:bg-accent/20 border border-accent/30 rounded-xl text-accent text-sm font-bold flex items-center gap-1 transition-all">
                <Plus size={14} /> Add
              </button>
            </div>
            {suggestions.length > 0 && (
              <div className="absolute top-full mt-1 left-0 right-0 bg-[#0d1117] border border-white/10 rounded-xl shadow-xl z-10 max-h-40 overflow-y-auto">
                {suggestions.map(s => (
                  <button key={s} onClick={() => addSymbol(s)}
                    className="w-full text-left px-4 py-2 text-sm text-white hover:bg-white/5 transition-colors">
                    {s}
                  </button>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {loading ? <Loading label="Fetching comparison data…" /> : error ? <ErrorBanner message={error} /> : !data ? <NoData /> : (
        <>
          {/* Normalised performance chart */}
          <div className="bg-white/3 border border-white/10 rounded-2xl p-5">
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 4 }}>
              <h3 style={{ fontSize: 12, fontWeight: 700, color: 'rgba(255,255,255,0.8)', textTransform: 'uppercase', letterSpacing: '0.08em', margin: 0 }}>Normalised Performance (Base = 100)</h3>
              <AIInsightsButton module="comparison" graph="comparison" symbol={symbols.join(',')} period={period} chartData={data} />
            </div>
            <p className="text-xs text-neutral/70 mb-3">All stocks start at 100 to allow fair comparison regardless of share price.</p>
            {!mergedSeries.length ? <NoData /> : (
              <ResponsiveContainer width="100%" height={320}>
                <LineChart data={mergedSeries} margin={{ top: 4, right: 8, left: 8, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#ffffff0a" />
                  <XAxis dataKey="date" tick={{ fill: '#8b949e', fontSize: 10 }} interval="preserveStartEnd" tickLine={false} axisLine={false} />
                  <YAxis tick={{ fill: '#8b949e', fontSize: 10 }} tickLine={false} axisLine={false} width={50} />
                  <Tooltip content={<ChartTooltip formatter={(_, v) => v.toFixed(2)} />} />
                  <Legend wrapperStyle={{ fontSize: 11, color: '#8b949e' }} />
                  <ReferenceLine y={100} stroke="#ffffff20" strokeDasharray="4 4" />
                  {symbols
                    .filter(s => data.data[s] && !data.data[s].error)
                    .map((s, i) => (
                      <Line key={s} type="monotone" dataKey={s}
                        stroke={PALETTE[i % PALETTE.length]}
                        strokeWidth={2} dot={false} connectNulls />
                    ))
                  }
                </LineChart>
              </ResponsiveContainer>
            )}
          </div>

          {/* Summary comparison table */}
          <div className="bg-white/3 border border-white/10 rounded-2xl p-5 overflow-x-auto">
            <SubTitle>Comparison Metrics</SubTitle>
            <table className="w-full text-sm border-collapse">
              <thead>
                <tr className="text-neutral border-b border-white/5 text-xs uppercase tracking-wider">
                  <th className="text-left py-2 pr-4">Stock</th>
                  <th className="text-right py-2 pr-4">Total Return</th>
                  <th className="text-right py-2 pr-4">Ann. Return</th>
                  <th className="text-right py-2 pr-4">Ann. Vol</th>
                  <th className="text-right py-2">Sharpe</th>
                </tr>
              </thead>
              <tbody>
                {summaryRows.map((row: any) => (
                  <tr key={row.symbol} className="border-b border-white/5 hover:bg-white/3">
                    <td className="py-2 pr-4 font-bold" style={{ color: row.color }}>
                      {row.symbol}
                      <span className="text-neutral text-xs font-normal ml-1 hidden sm:inline">{row.company_name}</span>
                    </td>
                    <td className={`py-2 pr-4 text-right font-semibold ${row.total_return_pct >= 0 ? 'text-bullish' : 'text-bearish'}`}>
                      {row.total_return_pct > 0 ? '+' : ''}{row.total_return_pct?.toFixed(2)}%
                    </td>
                    <td className={`py-2 pr-4 text-right ${row.ann_return_pct >= 0 ? 'text-bullish' : 'text-bearish'}`}>
                      {row.ann_return_pct > 0 ? '+' : ''}{row.ann_return_pct?.toFixed(2)}%
                    </td>
                    <td className="py-2 pr-4 text-right text-white">{row.ann_vol_pct?.toFixed(2)}%</td>
                    <td className={`py-2 text-right ${row.sharpe_ratio >= 1 ? 'text-bullish' : row.sharpe_ratio >= 0 ? 'text-white' : 'text-bearish'}`}>
                      {row.sharpe_ratio?.toFixed(3) ?? '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Bar chart: ann returns */}
          <div className="bg-white/3 border border-white/10 rounded-2xl p-5">
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
              <h3 style={{ fontSize: 12, fontWeight: 700, color: 'rgba(255,255,255,0.8)', textTransform: 'uppercase', letterSpacing: '0.08em', margin: 0 }}>Annualised Return Comparison</h3>
              <AIInsightsButton module="comparison" graph="comparison" symbol={symbols.join(',')} period={period} chartData={data} />
            </div>
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={summaryRows} margin={{ top: 4, right: 8, left: 8, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#ffffff0a" />
                <XAxis dataKey="symbol" tick={{ fill: '#8b949e', fontSize: 11 }} tickLine={false} axisLine={false} />
                <YAxis tick={{ fill: '#8b949e', fontSize: 10 }} tickLine={false} axisLine={false} tickFormatter={v => `${v.toFixed(0)}%`} width={40} />
                <Tooltip content={<ChartTooltip formatter={(_, v) => `${v.toFixed(2)}%`} />} />
                <ReferenceLine y={0} stroke="#ffffff30" />
                <Bar dataKey="ann_return_pct" name="Ann. Return %">
                  {summaryRows.map((row: any, i: number) => (
                    <Cell key={i} fill={row.color} fillOpacity={0.8} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* Risk vs return scatter */}
          <div className="bg-white/3 border border-white/10 rounded-2xl p-5">
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 4 }}>
              <h3 style={{ fontSize: 12, fontWeight: 700, color: 'rgba(255,255,255,0.8)', textTransform: 'uppercase', letterSpacing: '0.08em', margin: 0 }}>Risk vs Return</h3>
              <AIInsightsButton module="comparison" graph="comparison" symbol={symbols.join(',')} period={period} chartData={data} />
            </div>
            <p className="text-xs text-neutral/70 mb-3">X = Annualised Volatility (risk), Y = Annualised Return. Top-left is ideal.</p>
            <ResponsiveContainer width="100%" height={260}>
              <ScatterChart margin={{ top: 20, right: 20, bottom: 20, left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#ffffff0a" />
                <XAxis type="number" dataKey="ann_vol_pct" name="Volatility" unit="%" tick={{ fill: '#8b949e', fontSize: 10 }} tickLine={false} axisLine={false} label={{ value: 'Volatility %', fill: '#57606a', fontSize: 10, position: 'insideBottom', offset: -10 }} />
                <YAxis type="number" dataKey="ann_return_pct" name="Return" unit="%" tick={{ fill: '#8b949e', fontSize: 10 }} tickLine={false} axisLine={false} width={50} />
                <Tooltip content={({ active, payload }) => {
                  if (!active || !payload?.length) return null;
                  const d = payload[0]?.payload;
                  return (
                    <div className="bg-[#0d1117] border border-white/10 rounded-xl p-3 text-xs shadow-xl">
                      <p className="font-bold text-white mb-1">{d?.symbol}</p>
                      <p className="text-neutral">Risk: {d?.ann_vol_pct?.toFixed(2)}%</p>
                      <p className="text-neutral">Return: {d?.ann_return_pct?.toFixed(2)}%</p>
                    </div>
                  );
                }} />
                <ReferenceLine y={0} stroke="#ffffff20" strokeDasharray="4 4" />
                {summaryRows.map((row: any, i: number) => (
                  <Scatter key={row.symbol} name={row.symbol} data={[row]} fill={row.color}>
                    <Cell fill={row.color} />
                  </Scatter>
                ))}
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        </>
      )}
    </div>
  );
};

export default StockComparisonPanel;
