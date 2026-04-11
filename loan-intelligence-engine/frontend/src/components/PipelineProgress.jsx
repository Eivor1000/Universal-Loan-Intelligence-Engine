import { CheckCircle, Loader2, Circle, AlertCircle } from 'lucide-react'

const STATUS_CONFIG = {
  pending:  { icon: Circle,       color: 'text-slate-600',  bg: 'bg-slate-800',     label: 'Pending' },
  running:  { icon: Loader2,      color: 'text-violet-400', bg: 'bg-violet-900/30', label: 'Running', spin: true },
  done:     { icon: CheckCircle,  color: 'text-emerald-400', bg: 'bg-emerald-900/20', label: 'Done' },
  error:    { icon: AlertCircle,  color: 'text-red-400',    bg: 'bg-red-900/20',    label: 'Error' },
}

export default function PipelineProgress({ stages }) {
  return (
    <div className="space-y-3">
      {stages.map((stage, idx) => {
        const cfg = STATUS_CONFIG[stage.status] || STATUS_CONFIG.pending
        const Icon = cfg.icon
        return (
          <div
            key={stage.id}
            className={`flex items-center gap-4 p-4 rounded-xl border border-white/5 transition-all ${cfg.bg}`}
          >
            {/* Step number */}
            <span className="text-slate-600 text-xs w-5 text-right flex-shrink-0">
              {idx + 1}
            </span>

            {/* Icon */}
            <Icon
              size={18}
              className={`${cfg.color} flex-shrink-0 ${cfg.spin ? 'animate-spin' : ''}`}
            />

            {/* Label */}
            <span
              className={`flex-1 text-sm font-medium ${
                stage.status === 'done'
                  ? 'text-slate-400 line-through decoration-slate-600'
                  : stage.status === 'running'
                  ? 'text-white'
                  : 'text-slate-500'
              }`}
            >
              {stage.name}
            </span>

            {/* Status badge */}
            <span
              className={`text-[10px] uppercase tracking-wide font-semibold px-2 py-0.5 rounded ${cfg.color} bg-black/20`}
            >
              {cfg.label}
            </span>
          </div>
        )
      })}
    </div>
  )
}
