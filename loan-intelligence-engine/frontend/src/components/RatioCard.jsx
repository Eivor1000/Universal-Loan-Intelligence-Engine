import { TrendingUp, TrendingDown, Minus } from 'lucide-react'
import RiskBadge from './RiskBadge'
import CitationTooltip from './CitationTooltip'

const TREND_CONFIG = {
  IMPROVING: { icon: TrendingDown, color: 'text-emerald-400' },
  DETERIORATING: { icon: TrendingUp, color: 'text-red-400' },
  STABLE: { icon: Minus, color: 'text-slate-400' },
  INSUFFICIENT_DATA: { icon: Minus, color: 'text-slate-600' },
}

export default function RatioCard({ ratio }) {
  const years = Object.keys(ratio.values).sort()
  const trendCfg = TREND_CONFIG[ratio.trend] || TREND_CONFIG.STABLE
  const TrendIcon = trendCfg.icon

  return (
    <div className="bg-slate-800/50 border border-white/5 rounded-xl p-4">
      {/* Header */}
      <div className="flex items-start justify-between mb-3">
        <div>
          <span className="text-white text-sm font-semibold">{ratio.ratio_name}</span>
          <div className="flex items-center gap-1 mt-0.5">
            <TrendIcon size={12} className={trendCfg.color} />
            <span className={`text-[10px] ${trendCfg.color}`}>{ratio.trend.replace('_', ' ')}</span>
          </div>
        </div>
        <RiskBadge rating={ratio.risk_flag} small />
      </div>

      {/* Year values */}
      <div className="flex gap-3 mb-3">
        {years.map(yr => (
          <div key={yr} className="flex flex-col">
            <span className="text-slate-500 text-[10px]">{yr}</span>
            <span className="text-white text-sm font-mono">
              {ratio.values[yr] !== null && ratio.values[yr] !== undefined
                ? ratio.values[yr]
                : '—'}
            </span>
          </div>
        ))}
      </div>

      {/* Benchmark */}
      <p className="text-slate-500 text-[10px] leading-relaxed border-t border-white/5 pt-2 mt-2">
        {ratio.benchmark_context}
      </p>

      {/* Citations */}
      {Object.keys(ratio.input_citations || {}).length > 0 && (
        <div className="mt-2">
          <CitationTooltip citations={ratio.input_citations} />
        </div>
      )}
    </div>
  )
}
