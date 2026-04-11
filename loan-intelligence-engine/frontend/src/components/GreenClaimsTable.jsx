import { AlertTriangle } from 'lucide-react'
import RiskBadge from './RiskBadge'

const VERDICT_CONFIG = {
  PASS:         { color: 'text-emerald-400', bg: 'bg-emerald-500/10' },
  FAIL:         { color: 'text-red-400',     bg: 'bg-red-500/10' },
  UNVERIFIABLE: { color: 'text-amber-400',   bg: 'bg-amber-500/10' },
}

export default function GreenClaimsTable({ claims, greenwashingRisk, contradictions }) {
  if (!claims?.length) {
    return (
      <p className="text-slate-500 text-sm">No ESG claims were identified in the documents.</p>
    )
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <h4 className="text-white font-semibold text-sm uppercase tracking-wider">
          ESG Claims ({claims.length})
        </h4>
        <div className="flex items-center gap-2">
          <span className="text-slate-500 text-xs">Greenwashing Risk:</span>
          <RiskBadge rating={greenwashingRisk} small />
        </div>
      </div>

      {/* Contradictions banner */}
      {contradictions?.length > 0 && (
        <div className="mb-4 bg-red-500/10 border border-red-500/30 rounded-lg p-3">
          <div className="flex items-center gap-2 mb-2">
            <AlertTriangle size={14} className="text-red-400" />
            <span className="text-red-400 text-xs font-semibold">
              {contradictions.length} Mathematical Contradiction{contradictions.length !== 1 ? 's' : ''} Detected
            </span>
          </div>
          {contradictions.map((c, i) => (
            <p key={i} className="text-red-300 text-xs leading-relaxed mb-1 last:mb-0">
              {c.explanation}
            </p>
          ))}
        </div>
      )}

      {/* Claims table */}
      <div className="space-y-3">
        {claims.map((claim, i) => {
          const vcfg = VERDICT_CONFIG[claim.verdict] || VERDICT_CONFIG.UNVERIFIABLE
          return (
            <div key={i} className="bg-slate-800/40 border border-white/5 rounded-lg p-4">
              <div className="flex items-start justify-between gap-3 mb-2">
                <p className="text-slate-300 text-xs leading-relaxed flex-1">
                  "{claim.claim_text}"
                </p>
                <span
                  className={`flex-shrink-0 text-[9px] font-bold px-2 py-0.5 rounded border ${vcfg.color} ${vcfg.bg} border-current/30`}
                >
                  {claim.verdict}
                </span>
              </div>
              <div className="flex flex-wrap gap-x-4 gap-y-1">
                <span className="text-slate-500 text-[10px]">
                  <span className="text-slate-400">Objective:</span> {claim.eu_taxonomy_objective}
                </span>
                <span className="text-slate-500 text-[10px]">
                  <span className="text-slate-400">Source:</span> {claim.document_filename}, p.{claim.page_number}
                </span>
                <span className={`text-[10px] ${claim.has_binding_covenant ? 'text-emerald-400' : 'text-amber-400'}`}>
                  {claim.has_binding_covenant ? '✓ Binding covenant' : '⚠ No binding covenant'}
                </span>
              </div>
              {claim.verdict_reasoning && (
                <p className="text-slate-500 text-[10px] mt-1.5 italic">{claim.verdict_reasoning}</p>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}
