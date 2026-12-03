/**
 * StockDatabasePanel.tsx
 *
 * A self-contained panel that connects to the Supabase database via the
 * /db/* backend endpoints.  It provides:
 *   - Database connection status badge
 *   - Stock selector dropdown (auto-populated from DB)
 *   - Date range picker
 *   - Historical price chart (OHLCV)
 *   - OHLCV data table with pagination
 *   - Technical indicator summary
 *   - Loading and error states
 */

import React, { useEffect, useState, useCallback, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Database, ChevronDown, RefreshCcw, AlertCircle, TrendingUp,
  TrendingDown, BarChart2, Calendar, Activity, Layers, ChevronLeft, ChevronRight
} from 'lucide-react';
import {
  AreaChart, Area, ResponsiveContainer, XAxis, YAxis, Tooltip, CartesianGrid
} from 'recharts';
import {
  getDbStatus, getDbSymbols, getDbOhlcv, getDbIndicators, getDbHistory
} from '../services/api';

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------
interface DbSymbol { symbol: string; company_name: string; exchange: string; sector: string; }
interface OhlcvBar  { date: string; open: number; high: number; low: number; close: number; volume: number; }
interface IndicatorSummary {
  sma_20: number | null; sma_50: number | null;
  ema_20: number | null; ema_50: number | null;
  rsi: number | null;
  macd_line: number | null; macd_signal: number | null; macd_histogram: number | null;
  annualised_vol_pct: number | null; atr: number | null;
  volume_strength: number | null; volume_trend: string | null;
}

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------
const fmt2 = (v: number | null | undefined) => v == null ? 'N/A' : v.toFixed(2);
const fmtINR = (v: number | null | undefined) => v == null ? 'N/A' : `₹${v.toLocaleString('en-IN', { minimumFractionDigits: 2 })}`;
const fmtVol  = (v: number | null | undefined) => {
  if (v == null) return 'N/A';
  if (v >= 1e7)  return (v / 1e7).toFixed(2) + ' Cr';
  if (v >= 1e5)  return (v / 1e5).toFixed(2) + ' L';
  return v.toLocaleString('en-IN');
};

const rsiColor = (v: number | null) => {
  if (v == null) return 'text-neutral';
  if (v > 70) return 'text-bearish';
  if (v < 30) return 'text-bullish';
  return 'text-white';
};

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------
const StockDatabasePanel: React.FC = () => {
  const [dbConnected,    setDbConnected]    = useState<boolean | null>(null);
  const [symbols,        setSymbols]        = useState<DbSymbol[]>([]);
  const [selectedSymbol, setSelectedSymbol] = useState<string>('');
  const [dropdownOpen,   setDropdownOpen]   = useState(false);
  const [searchQuery,    setSearchQuery]    = useState('');
  // Ref for the entire dropdown container — used for outside-click detection
  const dropdownRef = useRef<HTMLDivElement>(null);

  const [startDate,      setStartDate]      = useState('');
  const [endDate,        setEndDate]        = useState('');

  const [ohlcvData,      setOhlcvData]      = useState<OhlcvBar[]>([]);
  const [indicators,     setIndicators]     = useState<IndicatorSummary | null>(null);
  const [page,           setPage]           = useState(1);
  const [hasMore,        setHasMore]        = useState(false);
  const [totalRows,      setTotalRows]      = useState(0);

  const [loadingSymbols, setLoadingSymbols] = useState(true);
  const [loadingData,    setLoadingData]    = useState(false);
  const [error,          setError]          = useState('');

  const PAGE_SIZE = 100;

  // ---------------------------------------------------------------------------
  // DB status check
  // ---------------------------------------------------------------------------
  useEffect(() => {
    getDbStatus()
      .then(d => setDbConnected(d.connected))
      .catch(() => setDbConnected(false));
  }, []);

  // ---------------------------------------------------------------------------
  // Load symbols on mount
  // ---------------------------------------------------------------------------
  useEffect(() => {
    if (dbConnected === false) { setLoadingSymbols(false); return; }
    if (dbConnected === null)  return; // still loading

    setLoadingSymbols(true);
    getDbSymbols()
      .then(d => {
        const list: DbSymbol[] = d.symbols || [];
        setSymbols(list);
        if (list.length > 0 && !selectedSymbol) setSelectedSymbol(list[0].symbol);
      })
      .catch(e => setError(e.message))
      .finally(() => setLoadingSymbols(false));
  }, [dbConnected]);

  // ---------------------------------------------------------------------------
  // Fetch OHLCV + indicators when symbol / dates / page change
  // ---------------------------------------------------------------------------
  const fetchData = useCallback(async (sym: string, pg: number) => {
    if (!sym) return;
    setLoadingData(true);
    setError('');
    try {
      const [ohlcvRes, indRes] = await Promise.all([
        getDbOhlcv(sym, {
          start_date: startDate || undefined,
          end_date:   endDate   || undefined,
          page:       pg,
          page_size:  PAGE_SIZE,
        }),
        getDbIndicators(sym, {
          start_date: startDate || undefined,
          end_date:   endDate   || undefined,
          limit:      365,
        }).catch(() => null),   // indicators are non-critical
      ]);

      setOhlcvData(ohlcvRes.data || []);
      setHasMore(ohlcvRes.has_more ?? false);
      setTotalRows((pg - 1) * PAGE_SIZE + (ohlcvRes.data?.length ?? 0));
      setIndicators(indRes?.summary ?? null);
    } catch (e: any) {
      setError(e.message || 'Failed to load data.');
    } finally {
      setLoadingData(false);
    }
  }, [startDate, endDate]);

  useEffect(() => {
    if (selectedSymbol) fetchData(selectedSymbol, page);
  }, [selectedSymbol, page, fetchData]);

  // Close dropdown when user clicks outside the selector container
  useEffect(() => {
    if (!dropdownOpen) return;
    const handleOutsideClick = (e: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node)) {
        setDropdownOpen(false);
        setSearchQuery('');
      }
    };
    // Use capture:false so the click on a stock option fires handleSymbolSelect first
    document.addEventListener('mousedown', handleOutsideClick);
    return () => document.removeEventListener('mousedown', handleOutsideClick);
  }, [dropdownOpen]);

  // Close on Escape key
  useEffect(() => {
    if (!dropdownOpen) return;
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') { setDropdownOpen(false); setSearchQuery(''); }
    };
    document.addEventListener('keydown', handleKey);
    return () => document.removeEventListener('keydown', handleKey);
  }, [dropdownOpen]);

  const handleApplyDates = () => { setPage(1); fetchData(selectedSymbol, 1); };
  const handleSymbolSelect = (sym: string) => {
    setSelectedSymbol(sym);
    setDropdownOpen(false);
    setSearchQuery('');
    setPage(1);
  };

  const filteredSymbols = symbols.filter(s =>
    s.symbol.toLowerCase().includes(searchQuery.toLowerCase()) ||
    s.company_name.toLowerCase().includes(searchQuery.toLowerCase())
  );

  // Chart data: last 60 bars for sparkline
  const chartData = ohlcvData.slice(-60).map(r => ({ date: r.date, close: r.close, volume: r.volume }));
  const chartTrend = chartData.length > 1
    ? chartData[chartData.length - 1].close >= chartData[0].close ? 'up' : 'down'
    : 'up';

  // ---------------------------------------------------------------------------
  // Render
  // ---------------------------------------------------------------------------
  return (
    <div className="space-y-6 w-full">

      {/* ── Header row ── */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <Database className="text-accent w-6 h-6" />
          <h2 className="text-xl font-bold text-white">Supabase Stock Database</h2>
        </div>

        {/* DB connection status badge */}
        <div className={`flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-bold border ${
          dbConnected === true  ? 'bg-bullish/10 border-bullish/30 text-bullish' :
          dbConnected === false ? 'bg-bearish/10  border-bearish/30  text-bearish' :
                                  'bg-neutral/10  border-neutral/30  text-neutral'
        }`}>
          <span className={`w-2 h-2 rounded-full ${
            dbConnected === true  ? 'bg-bullish animate-pulse' :
            dbConnected === false ? 'bg-bearish' :
                                    'bg-neutral  animate-pulse'
          }`} />
          {dbConnected === true ? 'DB Connected' : dbConnected === false ? 'DB Offline' : 'Connecting…'}
        </div>
      </div>

      {/* ── Controls ── */}
      <div className="glass p-5 rounded-2xl flex flex-wrap gap-4 items-end">

        {/* Symbol dropdown */}
        <div className="flex flex-col gap-1 min-w-[220px] flex-1">
          <label className="text-xs text-neutral font-semibold uppercase tracking-wider">Stock</label>
          <div className="relative" ref={dropdownRef}>
            <button
              onClick={() => { setDropdownOpen(true); setSearchQuery(''); }}
              className="w-full flex items-center justify-between px-4 py-2.5 bg-panel border border-white/10 rounded-xl text-sm text-white hover:border-accent/50 transition-colors"
            >
              <span>{selectedSymbol || (loadingSymbols ? 'Loading…' : 'Select stock')}</span>
              <ChevronDown size={16} className={`text-neutral transition-transform ${dropdownOpen ? 'rotate-180' : ''}`} />
            </button>

            <AnimatePresence>
              {dropdownOpen && (
                <motion.div
                  initial={{ opacity: 0, y: -6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -6 }}
                  className="absolute z-50 top-full mt-1 w-full bg-[#0d1117] border border-white/10 rounded-xl shadow-xl overflow-hidden"
                >
                  <div className="p-2 border-b border-white/5">
                    <input
                      autoFocus
                      value={searchQuery}
                      onChange={e => setSearchQuery(e.target.value)}
                      placeholder="Search symbol or name…"
                      className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-1.5 text-sm text-white placeholder:text-neutral outline-none"
                    />
                  </div>
                  <div className="max-h-56 overflow-y-auto">
                    {filteredSymbols.length === 0 ? (
                      <p className="text-neutral text-sm text-center py-4">No matches</p>
                    ) : filteredSymbols.map(s => (
                      <button
                        key={s.symbol}
                        onClick={() => handleSymbolSelect(s.symbol)}
                        className={`w-full text-left px-4 py-2.5 text-sm hover:bg-white/5 transition-colors flex justify-between items-center ${s.symbol === selectedSymbol ? 'text-accent bg-accent/5' : 'text-white'}`}
                      >
                        <span className="font-medium">{s.symbol}</span>
                        <span className="text-neutral text-xs truncate max-w-[140px]">{s.company_name}</span>
                      </button>
                    ))}
                  </div>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        </div>

        {/* Date pickers */}
        <div className="flex flex-col gap-1">
          <label className="text-xs text-neutral font-semibold uppercase tracking-wider flex items-center gap-1">
            <Calendar size={12} /> From
          </label>
          <input
            type="date" value={startDate} onChange={e => setStartDate(e.target.value)}
            className="px-3 py-2.5 bg-panel border border-white/10 rounded-xl text-sm text-white outline-none hover:border-accent/50 transition-colors [color-scheme:dark]"
          />
        </div>
        <div className="flex flex-col gap-1">
          <label className="text-xs text-neutral font-semibold uppercase tracking-wider flex items-center gap-1">
            <Calendar size={12} /> To
          </label>
          <input
            type="date" value={endDate} onChange={e => setEndDate(e.target.value)}
            className="px-3 py-2.5 bg-panel border border-white/10 rounded-xl text-sm text-white outline-none hover:border-accent/50 transition-colors [color-scheme:dark]"
          />
        </div>

        <button
          onClick={handleApplyDates}
          className="px-5 py-2.5 bg-accent/10 hover:bg-accent/20 border border-accent/30 rounded-xl text-sm text-accent font-bold transition-all"
        >
          Apply
        </button>

        {/* Reload */}
        <button
          onClick={() => { setPage(1); fetchData(selectedSymbol, 1); }}
          className="px-3 py-2.5 bg-white/5 hover:bg-white/10 border border-white/10 rounded-xl text-neutral hover:text-white transition-all"
          title="Reload"
        >
          <RefreshCcw size={16} className={loadingData ? 'animate-spin' : ''} />
        </button>
      </div>

      {/* ── Error banner ── */}
      {error && (
        <div className="flex items-center gap-3 p-4 bg-bearish/10 border border-bearish/30 rounded-xl text-bearish text-sm">
          <AlertCircle size={18} /> {error}
        </div>
      )}

      {/* ── Main content ── */}
      {loadingData ? (
        <div className="flex items-center justify-center h-48">
          <RefreshCcw className="text-accent animate-spin w-8 h-8" />
        </div>
      ) : ohlcvData.length > 0 ? (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">

          {/* Chart – spans 2 cols */}
          <div className="lg:col-span-2 glass p-5 rounded-2xl">
            <h3 className="text-sm font-bold text-white mb-4 flex items-center gap-2">
              <Activity size={16} className="text-accent" />
              Price History — {selectedSymbol}
              <span className="text-neutral text-xs font-normal ml-auto">{ohlcvData.length} records loaded</span>
            </h3>
            <ResponsiveContainer width="100%" height={260}>
              <AreaChart data={chartData} margin={{ top: 4, right: 8, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="closeGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%"  stopColor={chartTrend === 'up' ? '#00ff88' : '#ff3366'} stopOpacity={0.3} />
                    <stop offset="95%" stopColor={chartTrend === 'up' ? '#00ff88' : '#ff3366'} stopOpacity={0}   />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#ffffff0a" />
                <XAxis dataKey="date" tick={{ fill: '#8b949e', fontSize: 10 }} tickLine={false} axisLine={false}
                  tickFormatter={d => d.slice(5)} interval="preserveStartEnd" />
                <YAxis tick={{ fill: '#8b949e', fontSize: 10 }} tickLine={false} axisLine={false}
                  tickFormatter={v => `₹${v.toFixed(0)}`} domain={['auto', 'auto']} width={60} />
                <Tooltip
                  contentStyle={{ background: '#0d1117', border: '1px solid #30363d', borderRadius: 8, fontSize: 12 }}
                  labelStyle={{ color: '#8b949e' }} itemStyle={{ color: '#fff' }}
                  formatter={(v: number) => [`₹${v.toFixed(2)}`, 'Close']}
                />
                <Area type="monotone" dataKey="close"
                  stroke={chartTrend === 'up' ? '#00ff88' : '#ff3366'}
                  fill="url(#closeGrad)" strokeWidth={2} dot={false} />
              </AreaChart>
            </ResponsiveContainer>
          </div>

          {/* Technical indicator summary */}
          <div className="glass p-5 rounded-2xl space-y-3">
            <h3 className="text-sm font-bold text-white mb-3 flex items-center gap-2">
              <BarChart2 size={16} className="text-accent" /> Indicators
            </h3>

            {indicators ? (
              <>
                {/* Trend indicators */}
                <div className="space-y-2 text-sm">
                  {[
                    { label: 'SMA 20', value: fmtINR(indicators.sma_20) },
                    { label: 'SMA 50', value: fmtINR(indicators.sma_50) },
                    { label: 'EMA 20', value: fmtINR(indicators.ema_20) },
                    { label: 'EMA 50', value: fmtINR(indicators.ema_50) },
                  ].map(({ label, value }) => (
                    <div key={label} className="flex justify-between items-center border-b border-white/5 pb-1.5">
                      <span className="text-neutral">{label}</span>
                      <span className="text-white font-medium">{value}</span>
                    </div>
                  ))}

                  {/* RSI */}
                  <div className="flex justify-between items-center border-b border-white/5 pb-1.5">
                    <span className="text-neutral">RSI (14)</span>
                    <span className={`font-bold ${rsiColor(indicators.rsi)}`}>{fmt2(indicators.rsi)}</span>
                  </div>

                  {/* MACD */}
                  <div className="flex justify-between items-center border-b border-white/5 pb-1.5">
                    <span className="text-neutral">MACD</span>
                    <span className={`font-medium ${(indicators.macd_histogram ?? 0) >= 0 ? 'text-bullish' : 'text-bearish'}`}>
                      {fmt2(indicators.macd_histogram)} hist
                    </span>
                  </div>

                  {/* Volatility */}
                  <div className="flex justify-between items-center border-b border-white/5 pb-1.5">
                    <span className="text-neutral">Ann. Vol</span>
                    <span className="text-white font-medium">{indicators.annualised_vol_pct != null ? `${fmt2(indicators.annualised_vol_pct)}%` : 'N/A'}</span>
                  </div>

                  {/* ATR */}
                  <div className="flex justify-between items-center border-b border-white/5 pb-1.5">
                    <span className="text-neutral">ATR</span>
                    <span className="text-white font-medium">{fmtINR(indicators.atr)}</span>
                  </div>

                  {/* Volume */}
                  <div className="flex justify-between items-center">
                    <span className="text-neutral">Volume</span>
                    <span className={`font-medium capitalize ${
                      indicators.volume_trend === 'high' ? 'text-bullish' :
                      indicators.volume_trend === 'low'  ? 'text-bearish' : 'text-white'
                    }`}>
                      {indicators.volume_trend ?? 'N/A'} ({fmt2(indicators.volume_strength)}x)
                    </span>
                  </div>
                </div>
              </>
            ) : (
              <p className="text-neutral text-sm text-center py-6">No indicator data</p>
            )}
          </div>

          {/* OHLCV Table */}
          <div className="lg:col-span-3 glass p-5 rounded-2xl">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <Layers size={16} className="text-accent" /> OHLCV Data
              </h3>
              {/* Pagination */}
              <div className="flex items-center gap-3 text-sm text-neutral">
                <span>Page {page} · {totalRows} rows</span>
                <button
                  disabled={page === 1}
                  onClick={() => setPage(p => p - 1)}
                  className="p-1.5 bg-white/5 hover:bg-white/10 rounded-lg disabled:opacity-30 transition"
                >
                  <ChevronLeft size={16} />
                </button>
                <button
                  disabled={!hasMore}
                  onClick={() => setPage(p => p + 1)}
                  className="p-1.5 bg-white/5 hover:bg-white/10 rounded-lg disabled:opacity-30 transition"
                >
                  <ChevronRight size={16} />
                </button>
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-neutral border-b border-white/5">
                    {['Date', 'Open', 'High', 'Low', 'Close', 'Volume'].map(col => (
                      <th key={col} className="text-left py-2 pr-4 font-semibold uppercase tracking-wider text-xs">{col}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {ohlcvData.slice(0, PAGE_SIZE).map((row, i) => {
                    const isUp = row.close >= row.open;
                    return (
                      <tr key={i} className="border-b border-white/5 hover:bg-white/3 transition-colors">
                        <td className="py-2 pr-4 text-neutral">{row.date}</td>
                        <td className="py-2 pr-4 text-white">₹{row.open?.toFixed(2)}</td>
                        <td className="py-2 pr-4 text-bullish">₹{row.high?.toFixed(2)}</td>
                        <td className="py-2 pr-4 text-bearish">₹{row.low?.toFixed(2)}</td>
                        <td className={`py-2 pr-4 font-semibold ${isUp ? 'text-bullish' : 'text-bearish'}`}>
                          <span className="flex items-center gap-1">
                            {isUp ? <TrendingUp size={12} /> : <TrendingDown size={12} />}
                            ₹{row.close?.toFixed(2)}
                          </span>
                        </td>
                        <td className="py-2 text-neutral">{fmtVol(row.volume)}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      ) : !loadingSymbols && selectedSymbol && !loadingData ? (
        <div className="flex flex-col items-center justify-center h-48 text-neutral text-sm gap-2">
          <Database size={32} className="opacity-30" />
          <p>No data available for <strong className="text-white">{selectedSymbol}</strong> in the selected date range.</p>
        </div>
      ) : null}
    </div>
  );
};

export default StockDatabasePanel;
