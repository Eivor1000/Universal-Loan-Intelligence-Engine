import { AlertTriangle, CheckCircle, HelpCircle, XCircle, ShieldAlert } from 'lucide-react'
import RiskBadge from './RiskBadge'

const STATUS_CFG = {
  VERIFIED:         { icon: CheckCircle, color: 'text-emerald-400', bg: 'bg-emerald-500/10', border: 'border-emerald-500/20', label: 'VERIFIED' },
  FAILS_TAXONOMY:   { icon: XCircle,     color: 'text-red-400',     bg: 'bg-red-500/10',     border: 'border-red-500/20',     label: 'FAILS TAXONOMY' },
  FLAGGED:          { icon: ShieldAlert, color: 'text-amber-400',   bg: 'bg-amber-500/10',   border: 'border-amber-500/20',   label: 'FLAGGED' },
  UNVERIFIABLE:     { icon: HelpCircle,  color: 'text-slate-400',   bg: 'bg-slate-700/40',   border: 'border-slate-600/20',   label: 'UNVERIFIABLE' },
  UNENFORCEABLE:    { icon: AlertTriangle,color:'text-orange-400',  bg: 'bg-orange-500/10',  border: 'border-orange-500/20',  label: 'UNENFORCEABLE' },
}

const SEV_CFG = {
  MATERIAL: 'text-red-400',
  MODERATE: 'text-amber-400',
  MINOR:    'text-slate-400',
}

export default function GreenClaimsTable({ findings }) {
  if (!findings) return null
  const { claims_detail = [], contradictions = [], greenwashing_risk_rating, total_claims } = findings

  if (total_claims === 0 && claims_detail.length === 0) {
    return <p className="text-slate-500 text-sm">No ESG claims were identified in the documents.</p>
  }

  return (
    <div className="space-y-6">
      {/* Summary bar */}
      <div className="flex flex-wrap items-center gap-3">
        <h4 className="text-white font-semibold text-sm uppercase tracking-wider flex-1">
          ESG Claims ({claims_detail.length})
        </h4>
        <div className="flex items-center gap-2">
          <span className="text-slate-400 text-xs">Greenwashing risk:</span>
          <RiskBadge rating={greenwashing_risk_rating} small />
        </div>
      </div>

      {/* Contradictions banner */}
      {contradictions.length > 0 && (
        <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-4">
          <div className="flex items-center gap-2 mb-2">
            <AlertTriangle size={14} className="text-red-400" />
            <span className="text-red-400 text-xs font-semibold">
              {contradictions.length} Contradiction{contradictions.length !== 1 ? 's' : ''} Detected
            </span>
          </div>
          <div className="space-y-2">
            {contradictions.map((c, i) => (
              <div key={i} className="text-xs">
                <span className={`font-semibold mr-1 ${SEV_CFG[c.severity] || 'text-slate-400'}`}>
                  [{c.severity}]
                </span>
                <span className="text-red-300">{c.claim_text}</span>
                <span className="text-slate-400"> — {c.contradicting_data}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Claims list */}
      <div className="space-y-3">
        {claims_detail.map((claim, i) => {
          const cfg = STATUS_CFG[claim.status] || STATUS_CFG.UNVERIFIABLE
          const Icon = cfg.icon
          return (
            <div
              key={claim.claim_id || i}
              className={`border rounded-xl p-4 ${cfg.bg} ${cfg.border}`}
            >
              <div className="flex items-start gap-3">
                <Icon size={14} className={`${cfg.color} flex-shrink-0 mt-0.5`} />
                <div className="flex-1 min-w-0">
                  <p className="text-slate-300 text-xs leading-relaxed">"{claim.claim_text}"</p>
                  <div className="flex flex-wrap gap-x-4 gap-y-1 mt-2">
                    {claim.source_page && (
                      <span className="text-slate-500 text-[10px]">Page {claim.source_page}</span>
                    )}
                    {claim.claim_type && (
                      <span className="text-slate-500 text-[10px]">Type: {claim.claim_type}</span>
                    )}
                    {claim.target_year && (
                      <span className="text-slate-500 text-[10px]">Target: {claim.target_year}</span>
                    )}
                  </div>
                  {claim.evidence && (
                    <p className="text-slate-500 text-[10px] mt-1.5 italic">{claim.evidence}</p>
                  )}
                </div>
                <span className={`text-[9px] font-bold px-2 py-0.5 rounded border flex-shrink-0 ${cfg.color} ${cfg.bg} ${cfg.border}`}>
                  {cfg.label}
                </span>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
