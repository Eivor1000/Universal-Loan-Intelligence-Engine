import { useState } from 'react'
import { Info } from 'lucide-react'

export default function CitationTooltip({ citations }) {
  const [open, setOpen] = useState(false)
  const entries = Object.entries(citations || {}).filter(([, v]) => v)

  if (!entries.length) return null

  return (
    <div className="relative inline-block">
      <button
        onMouseEnter={() => setOpen(true)}
        onMouseLeave={() => setOpen(false)}
        onClick={() => setOpen(o => !o)}
        className="flex items-center gap-1 text-slate-500 hover:text-slate-300 transition-colors"
      >
        <Info size={11} />
        <span className="text-[10px]">Sources</span>
      </button>
      {open && (
        <div className="absolute bottom-full left-0 mb-1 z-50 w-72 bg-slate-800 border border-white/10 rounded-lg shadow-xl p-3">
          <p className="text-slate-400 text-[10px] font-semibold mb-2 uppercase tracking-wide">
            Data Sources
          </p>
          <ul className="space-y-1">
            {entries.map(([key, val]) => (
              <li key={key} className="text-[10px] text-slate-300">
                <span className="text-slate-500">{key.replace(/_source$/, '').replace(/_/g, ' ')}:</span>{' '}
                {val}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}
