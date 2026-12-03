/**
 * analysis/AnalysisShared.tsx
 * Shared utilities, types, and sub-components used across all 5 analysis panels.
 */
import React from 'react';
import { RefreshCcw, AlertCircle, ChevronLeft } from 'lucide-react';
import { motion } from 'framer-motion';

// ─── Period selector ─────────────────────────────────────────────────────────
export type Period = '1M' | '3M' | '6M' | '1Y' | '3Y' | '5Y' | 'ALL';
export const PERIODS: Period[] = ['1M', '3M', '6M', '1Y', '3Y', '5Y', 'ALL'];

export const PeriodBar: React.FC<{
  value: Period;
  onChange: (p: Period) => void;
  options?: Period[];
}> = ({ value, onChange, options = PERIODS }) => (
  <div className="flex bg-white/5 p-1 rounded-xl border border-white/10 shadow-inner gap-0.5">
    {options.map(p => (
      <button
        key={p}
        onClick={() => onChange(p)}
        className={`px-3 py-1 text-xs font-bold rounded-lg transition-all ${
          value === p ? 'bg-accent/20 text-accent shadow-sm' : 'text-neutral hover:text-white'
        }`}
      >
        {p}
      </button>
    ))}
  </div>
);

// ─── Loading spinner ──────────────────────────────────────────────────────────
export const Loading: React.FC<{ label?: string }> = ({ label = 'Loading data…' }) => (
  <div className="flex flex-col items-center justify-center h-48 gap-3">
    <RefreshCcw className="text-accent animate-spin w-8 h-8" />
    <span className="text-neutral text-sm">{label}</span>
  </div>
);

// ─── Error banner ─────────────────────────────────────────────────────────────
export const ErrorBanner: React.FC<{ message: string }> = ({ message }) => (
  <div className="flex items-start gap-3 p-4 bg-bearish/10 border border-bearish/30 rounded-xl text-bearish text-sm">
    <AlertCircle size={18} className="shrink-0 mt-0.5" />
    <span>{message}</span>
  </div>
);

// ─── Metric card ─────────────────────────────────────────────────────────────
export const MetricCard: React.FC<{
  label: string;
  value: string | number | null | undefined;
  sub?: string;
  color?: 'green' | 'red' | 'blue' | 'neutral';
}> = ({ label, value, sub, color = 'neutral' }) => {
  const colorMap = {
    green:   'text-bullish',
    red:     'text-bearish',
    blue:    'text-accent',
    neutral: 'text-white',
  };
  return (
    <div className="bg-white/5 border border-white/10 rounded-2xl p-4 flex flex-col gap-1">
      <span className="text-xs text-neutral uppercase tracking-wider">{label}</span>
      <span className={`text-xl font-bold ${colorMap[color]}`}>
        {value === null || value === undefined ? '—' : value}
      </span>
      {sub && <span className="text-xs text-neutral/70">{sub}</span>}
    </div>
  );
};

// ─── Back button ─────────────────────────────────────────────────────────────
export const BackButton: React.FC<{ onClick: () => void }> = ({ onClick }) => (
  <button
    onClick={onClick}
    className="flex items-center gap-2 text-neutral hover:text-white transition-colors text-sm font-medium"
  >
    <ChevronLeft size={16} />
    Back to Dashboard
  </button>
);

// ─── Panel header ─────────────────────────────────────────────────────────────
export const PanelHeader: React.FC<{
  title: string;
  symbol: string;
  companyName?: string;
  icon: React.ReactNode;
  onBack: () => void;
  right?: React.ReactNode;
}> = ({ title, symbol, companyName, icon, onBack, right }) => (
  <div className="flex flex-wrap items-start justify-between gap-4 mb-6">
    <div>
      <BackButton onClick={onBack} />
      <div className="flex items-center gap-3 mt-3">
        <span className="text-accent">{icon}</span>
        <div>
          <h2 className="text-xl font-bold text-white">{title}</h2>
          <p className="text-neutral text-sm">{companyName || symbol} <span className="text-neutral/60">· {symbol}</span></p>
        </div>
      </div>
    </div>
    {right}
  </div>
);

// ─── Tooltip helper ───────────────────────────────────────────────────────────
export const ChartTooltip: React.FC<{
  active?: boolean;
  payload?: any[];
  label?: string;
  formatter?: (name: string, value: number) => string;
}> = ({ active, payload, label, formatter }) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-[#0d1117] border border-white/10 rounded-xl p-3 text-xs shadow-xl">
      <p className="text-neutral mb-1.5">{label}</p>
      {payload.map((p: any, i: number) => (
        <p key={i} style={{ color: p.color || '#fff' }} className="font-semibold">
          {p.name}: {formatter ? formatter(p.name, p.value) : p.value?.toFixed?.(2) ?? p.value}
        </p>
      ))}
    </div>
  );
};

// ─── No-data placeholder ──────────────────────────────────────────────────────
export const NoData: React.FC<{ message?: string }> = ({ message = 'No data available for this period.' }) => (
  <div className="flex items-center justify-center h-32 text-neutral text-sm">
    {message}
  </div>
);

// ─── Section sub-title ───────────────────────────────────────────────────────
export const SubTitle: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <h3 className="text-sm font-bold text-white/80 uppercase tracking-wider mb-3">{children}</h3>
);
