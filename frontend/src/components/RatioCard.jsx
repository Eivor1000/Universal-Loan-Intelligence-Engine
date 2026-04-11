import RiskBadge from './RiskBadge'
import { TrendingUp, TrendingDown, Minus } from 'lucide-react'

const TREND = {
  IMPROVING:        { icon: TrendingUp,   color: 'text-emerald-400', label: 'Improving' },
  DETERIORATING:    { icon: TrendingDown, color: 'text-red-400',     label: 'Deteriorating' },
  STABLE:           { icon: Minus,        color: 'text-slate-400',   label: 'Stable' },
  INSUFFICIENT_DATA:{ icon: Minus,        color: 'text-slate-600',   label: 'No trend data' },
}

function fmt(v) {
  if (v === null || v === undefined) return '—'
  if (typeof v === 'number') return v.toFixed(2)
  return String(v)
}

export default function RatioCard({ ratio }) {
  const years = Object.keys(ratio.values || {}).sort()
  const trendCfg = TREND[ratio.trend] || TREND.STABLE
  const TrendIcon = trendCfg.icon

  return (
    <div className="bg-slate-800/50 border border-white/5 rounded-xl p-4">
      {/* Header */}
      <div className="flex items-start justify-between mb-3">
        <div>
          <p className="text-white text-sm font-semibold leading-tight">{ratio.ratio_name}</p>
          <div className="flex items-center gap-1 mt-1">
            <TrendIcon size={11} className={trendCfg.color} />
            <span className={`text-[10px] ${trendCfg.color}`}>{trendCfg.label}</span>
          </div>
        </div>
        <RiskBadge rating={ratio.risk_flag} small />
      </div>

      {/* Year values */}
      {years.length > 0 && (
        <div className="flex gap-4 mb-3">
          {years.map(yr => (
            <div key={yr} className="flex flex-col">
              <span className="text-slate-500 text-[10px]">{yr}</span>
              <span className="text-white text-sm font-mono">{fmt(ratio.values[yr])}</span>
            </div>
          ))}
        </div>
      )}

      {/* Benchmark */}
      {ratio.benchmark_context && (
        <p className="text-slate-500 text-[10px] leading-relaxed border-t border-white/5 pt-2">
          {ratio.benchmark_context}
        </p>
      )}
    </div>
  )
}
