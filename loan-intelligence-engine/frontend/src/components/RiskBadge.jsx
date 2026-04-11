const CONFIGS = {
  HIGH:               { bg: 'bg-red-500/20',     text: 'text-red-400',     border: 'border-red-500/30',     label: 'HIGH RISK' },
  MEDIUM:             { bg: 'bg-amber-500/20',    text: 'text-amber-400',   border: 'border-amber-500/30',   label: 'MEDIUM RISK' },
  LOW:                { bg: 'bg-emerald-500/20',  text: 'text-emerald-400', border: 'border-emerald-500/30', label: 'LOW RISK' },
  RED_FLAG:           { bg: 'bg-red-500/20',      text: 'text-red-400',     border: 'border-red-500/30',     label: 'RED FLAG' },
  WATCH:              { bg: 'bg-amber-500/20',    text: 'text-amber-400',   border: 'border-amber-500/30',   label: 'WATCH' },
  OK:                 { bg: 'bg-emerald-500/20',  text: 'text-emerald-400', border: 'border-emerald-500/30', label: 'OK' },
  'N/A':              { bg: 'bg-slate-700/40',    text: 'text-slate-500',   border: 'border-slate-600/30',   label: 'N/A' },
  INSUFFICIENT_DATA:  { bg: 'bg-slate-700/40',    text: 'text-slate-500',   border: 'border-slate-600/30',   label: 'NO DATA' },
}

export default function RiskBadge({ rating, small = false }) {
  const cfg = CONFIGS[rating] || CONFIGS['N/A']
  return (
    <span
      className={`inline-flex items-center rounded font-bold border ${cfg.bg} ${cfg.text} ${cfg.border} ${
        small ? 'text-[9px] px-1.5 py-0.5' : 'text-xs px-2.5 py-1'
      }`}
    >
      {cfg.label}
    </span>
  )
}
