/**
 * QuantAnalysisSection.tsx
 *
 * Displays five interactive analysis cards that replace the "Recent Intel Feed".
 * Each card opens a full-screen detailed panel via a slide-up modal.
 *
 * All five panels are fully connected to the currently selected stock symbol
 * via the shared `symbol` prop passed down from Dashboard.tsx.
 *
 * Card data is pre-fetched on mount so preview metrics are shown immediately.
 */
import React, { useState, useEffect, useCallback, Component } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  TrendingUp, Scale, GitCompareArrows, TrendingDown, Activity,
  ArrowRight, X
} from 'lucide-react';
import {
  getAnalysisHistorical,
  getAnalysisRiskReturn,
  getAnalysisDrawdown,
  getAnalysisVolatility,
} from '../services/api';
import HistoricalPerformancePanel from './analysis/HistoricalPerformancePanel';
import RiskReturnPanel             from './analysis/RiskReturnPanel';
import StockComparisonPanel        from './analysis/StockComparisonPanel';
import DrawdownPanel               from './analysis/DrawdownPanel';
import VolatilityPanel             from './analysis/VolatilityPanel';

type ModuleKey = 'historical' | 'risk' | 'compare' | 'drawdown' | 'volatility';

// ─── Error Boundary — prevents a single panel crash from blanking the dashboard ─
class PanelErrorBoundary extends Component<
  { children: React.ReactNode },
  { hasError: boolean; message: string }
> {
  constructor(props: { children: React.ReactNode }) {
    super(props);
    this.state = { hasError: false, message: '' };
  }
  static getDerivedStateFromError(err: Error) {
    return { hasError: true, message: err.message };
  }
  componentDidCatch(err: Error, info: React.ErrorInfo) {
    console.error('[PanelErrorBoundary]', err, info.componentStack);
  }
  render() {
    if (this.state.hasError) {
      return (
        <div style={{ padding: 24, background: 'rgba(255,51,102,0.08)', border: '1px solid rgba(255,51,102,0.25)', borderRadius: 16, color: '#ff6680', fontSize: 13 }}>
          <strong>Analysis panel encountered an error.</strong>
          <p style={{ marginTop: 8, opacity: 0.7, fontSize: 11 }}>{this.state.message}</p>
          <button
            onClick={() => this.setState({ hasError: false, message: '' })}
            style={{ marginTop: 12, padding: '6px 14px', background: 'rgba(255,51,102,0.15)', border: '1px solid rgba(255,51,102,0.3)', borderRadius: 8, color: '#ff6680', cursor: 'pointer', fontSize: 12 }}
          >
            Try again
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}

interface CardConfig {
  key:         ModuleKey;
  title:       string;
  description: string;
  icon:        React.ReactNode;
  accentColor: string;
  fetchPreview: (symbol: string) => Promise<{ metric1: string; metric2: string }>;
}

const CARDS: CardConfig[] = [
  {
    key:         'historical',
    title:       'Historical Performance',
    description: 'Price history, returns and trends',
    icon:        <TrendingUp size={22} />,
    accentColor: '#00ff88',
    fetchPreview: async (symbol) => {
      try {
        const d = await getAnalysisHistorical(symbol, '1Y');
        const ret = d.total_return_pct;
        return {
          metric1: `1Y Return: ${ret >= 0 ? '+' : ''}${ret?.toFixed(2)}%`,
          metric2: `${d.bar_count} trading days`,
        };
      } catch { return { metric1: '1Y Return: —', metric2: '' }; }
    },
  },
  {
    key:         'risk',
    title:       'Risk & Return',
    description: 'Sharpe, Beta and annualised returns',
    icon:        <Scale size={22} />,
    accentColor: '#3b82d4',
    fetchPreview: async (symbol) => {
      try {
        const d = await getAnalysisRiskReturn(symbol, '1Y');
        return {
          metric1: `Sharpe: ${d.sharpe_ratio?.toFixed(2) ?? '—'}`,
          metric2: `Ann.Vol: ${d.ann_volatility_pct?.toFixed(1)}%`,
        };
      } catch { return { metric1: 'Sharpe: —', metric2: '' }; }
    },
  },
  {
    key:         'compare',
    title:       'Stock Comparisons',
    description: 'Compare multiple stocks',
    icon:        <GitCompareArrows size={22} />,
    accentColor: '#7c5cd8',
    fetchPreview: async (symbol) => ({
      metric1: `Primary: ${symbol}`,
      metric2: 'Add stocks to compare',
    }),
  },
  {
    key:         'drawdown',
    title:       'Drawdown Analysis',
    description: 'Maximum losses and recovery',
    icon:        <TrendingDown size={22} />,
    accentColor: '#ff3366',
    fetchPreview: async (symbol) => {
      try {
        const d = await getAnalysisDrawdown(symbol, '3Y');
        return {
          metric1: `MDD: ${d.max_drawdown_pct?.toFixed(2)}%`,
          metric2: `Current: ${d.current_drawdown_pct?.toFixed(2)}%`,
        };
      } catch { return { metric1: 'MDD: —', metric2: '' }; }
    },
  },
  {
    key:         'volatility',
    title:       'Volatility Analysis',
    description: 'Historical volatility, rolling volatility and price fluctuations',
    icon:        <Activity size={22} />,
    accentColor: '#fbbf24',
    fetchPreview: async (symbol) => {
      try {
        const d = await getAnalysisVolatility(symbol, '1Y');
        return {
          metric1: `Ann.Vol(20d): ${d.ann_vol_20d_pct?.toFixed(1)}%`,
          metric2: `Full: ${d.ann_vol_full_pct?.toFixed(1)}%`,
        };
      } catch { return { metric1: 'Vol: —', metric2: '' }; }
    },
  },
];

// ─── Preview card ─────────────────────────────────────────────────────────────
const AnalysisCard: React.FC<{
  config:   CardConfig;
  symbol:   string;
  onClick:  () => void;
}> = ({ config, symbol, onClick }) => {
  const [preview, setPreview] = useState({ metric1: '…', metric2: '…' });

  useEffect(() => {
    setPreview({ metric1: '…', metric2: '…' });
    config.fetchPreview(symbol).then(setPreview);
  }, [symbol, config]);

  return (
    <motion.div
      whileHover={{ y: -3, scale: 1.01 }}
      whileTap={{ scale: 0.98 }}
      onClick={onClick}
      className="glass border border-white/10 rounded-2xl p-5 cursor-pointer group relative overflow-hidden hover:border-white/20 transition-all"
    >
      {/* Subtle glow on hover */}
      <div
        className="absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none rounded-2xl"
        style={{ background: `radial-gradient(circle at 20% 20%, ${config.accentColor}08 0%, transparent 70%)` }}
      />

      <div className="flex items-start gap-3 mb-3">
        <div
          className="p-2 rounded-xl"
          style={{ background: `${config.accentColor}15`, color: config.accentColor }}
        >
          {config.icon}
        </div>
        <div className="flex-1 min-w-0">
          <h4 className="font-bold text-white text-sm">{config.title}</h4>
          <p className="text-neutral text-xs mt-0.5 line-clamp-2">{config.description}</p>
        </div>
      </div>

      <div className="space-y-1 mb-4">
        <p className="text-xs font-semibold" style={{ color: config.accentColor }}>{preview.metric1}</p>
        {preview.metric2 && <p className="text-xs text-neutral">{preview.metric2}</p>}
      </div>

      <div
        className="flex items-center gap-1 text-xs font-bold transition-colors"
        style={{ color: config.accentColor }}
      >
        VIEW ANALYSIS
        <ArrowRight size={12} className="group-hover:translate-x-1 transition-transform" />
      </div>
    </motion.div>
  );
};

// ─── Full-screen detail modal ─────────────────────────────────────────────────
const DetailModal: React.FC<{
  moduleKey: ModuleKey;
  symbol:    string;
  onClose:   () => void;
}> = ({ moduleKey, symbol, onClose }) => {
  const panelProps = { symbol, onBack: onClose };

  const Panel = {
    historical: HistoricalPerformancePanel,
    risk:       RiskReturnPanel,
    compare:    StockComparisonPanel,
    drawdown:   DrawdownPanel,
    volatility: VolatilityPanel,
  }[moduleKey];

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-stretch justify-center"
      onClick={(e) => e.target === e.currentTarget && onClose()}
    >
      <motion.div
        initial={{ y: '100%' }}
        animate={{ y: 0 }}
        exit={{ y: '100%' }}
        transition={{ type: 'spring', damping: 30, stiffness: 300 }}
        className="bg-[#0d1117] border-t border-white/10 w-full max-w-5xl overflow-y-auto relative"
        style={{ marginTop: '5vh', borderRadius: '24px 24px 0 0' }}
      >
        {/* Sticky close header */}
        <div className="sticky top-0 z-10 flex items-center justify-between px-6 py-4 border-b border-white/5 bg-[#0d1117]/95 backdrop-blur-sm">
          <span className="text-sm text-neutral font-medium">Stock Performance & Quantitative Analysis</span>
          <button
            onClick={onClose}
            className="p-2 hover:bg-white/10 rounded-xl transition-colors text-neutral hover:text-white"
          >
            <X size={18} />
          </button>
        </div>

        <div className="p-6">
          <PanelErrorBoundary>
            <Panel {...panelProps} />
          </PanelErrorBoundary>
        </div>
      </motion.div>
    </motion.div>
  );
};

// ─── Main exported component ──────────────────────────────────────────────────
const QuantAnalysisSection: React.FC<{ symbol: string }> = ({ symbol }) => {
  const [openModule, setOpenModule] = useState<ModuleKey | null>(null);

  // Close modal on symbol change to prevent stale data flash
  useEffect(() => { setOpenModule(null); }, [symbol]);

  return (
    <>
      <div className="glass p-5 rounded-3xl">
        {/* Section header */}
        <div className="flex items-center justify-between mb-5">
          <h3 className="font-bold text-white text-base uppercase tracking-widest flex items-center gap-2">
            <Activity size={16} className="text-accent" />
            Stock Performance &amp; Quantitative Analysis
          </h3>
          <span className="text-xs px-2 py-1 rounded-full bg-accent/10 border border-accent/20 text-accent font-bold">
            Dynamic
          </span>
        </div>

        {/* 2 × 2 grid + 1 wide */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {CARDS.slice(0, 4).map(card => (
            <AnalysisCard
              key={card.key}
              config={card}
              symbol={symbol}
              onClick={() => setOpenModule(card.key)}
            />
          ))}
        </div>
        {/* 5th card full width */}
        <div className="mt-4">
          <AnalysisCard
            config={CARDS[4]}
            symbol={symbol}
            onClick={() => setOpenModule(CARDS[4].key)}
          />
        </div>
      </div>

      {/* Detail modal */}
      <AnimatePresence>
        {openModule && (
          <DetailModal
            moduleKey={openModule}
            symbol={symbol}
            onClose={() => setOpenModule(null)}
          />
        )}
      </AnimatePresence>
    </>
  );
};

export default QuantAnalysisSection;
