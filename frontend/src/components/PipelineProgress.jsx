import { CheckCircle, Loader2, Circle, AlertCircle } from 'lucide-react'

const STATUS = {
  pending: { icon: Circle,      color: 'text-slate-600',   bg: 'bg-slate-800/50',      label: 'Pending' },
  running: { icon: Loader2,     color: 'text-violet-400',  bg: 'bg-violet-900/30',     label: 'Running', spin: true },
  done:    { icon: CheckCircle, color: 'text-emerald-400', bg: 'bg-emerald-950/30',    label: 'Done' },
  error:   { icon: AlertCircle, color: 'text-red-400',     bg: 'bg-red-950/30',        label: 'Error' },
}

export default function PipelineProgress({ stages }) {
  return (
    <div className="space-y-2.5">
      {stages.map((stage, idx) => {
        const cfg = STATUS[stage.status] || STATUS.pending
        const Icon = cfg.icon
        return (
          <div
            key={stage.id}
            className={`flex items-center gap-4 px-5 py-3.5 rounded-xl border border-white/5 transition-all duration-500 ${cfg.bg}`}
          >
            <span className="text-slate-600 text-xs w-4 text-right flex-shrink-0">{idx + 1}</span>
            <Icon
              size={16}
              className={`flex-shrink-0 ${cfg.color} ${cfg.spin ? 'animate-spin' : ''}`}
            />
            <span
              className={`flex-1 text-sm font-medium transition-colors ${
                stage.status === 'done'
                  ? 'text-slate-500 line-through decoration-slate-600'
                  : stage.status === 'running'
                  ? 'text-white'
                  : 'text-slate-500'
              }`}
            >
              {stage.name}
            </span>
            <span className={`text-[10px] uppercase tracking-wide font-semibold ${cfg.color}`}>
              {cfg.label}
            </span>
          </div>
        )
      })}
    </div>
  )
}
