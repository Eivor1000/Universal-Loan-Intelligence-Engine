import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { FileText, AlertTriangle, CheckCircle, TrendingDown, TrendingUp, Minus } from 'lucide-react'
import RatioCard from '../components/RatioCard'
import RiskBadge from '../components/RiskBadge'
import GreenClaimsTable from '../components/GreenClaimsTable'
import ChatInterface from '../components/ChatInterface'
import { fetchResults } from '../services/api'

const SECTION_LABELS = {
  '1_executive_summary': 'Executive Summary',
  '2_borrower_overview': 'Borrower Overview',
  '3_financial_performance': 'Financial Performance',
  '4_leverage_analysis': 'Leverage Analysis',
  '5_liquidity_analysis': 'Liquidity Analysis',
  '6_debt_service_capacity': 'Debt Service Capacity',
  '7_specialist_findings': 'Specialist Findings',
  '8_key_risks': 'Key Risks',
  '9_recommendation': 'Recommendation',
}

export default function ReportPage({ sessionId }) {
  const navigate = useNavigate()
  const [results, setResults] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [activeSection, setActiveSection] = useState('1_executive_summary')

  useEffect(() => {
    fetchResults(sessionId)
      .then(setResults)
      .catch(e => setError(e.message))
      .finally(() => setLoading(false))
  }, [sessionId])

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-900 flex items-center justify-center text-slate-400">
        Loading report…
      </div>
    )
  }

  if (error || !results) {
    return (
      <div className="min-h-screen bg-slate-900 flex items-center justify-center flex-col gap-4">
        <p className="text-red-400">{error || 'Report not found.'}</p>
        <button onClick={() => navigate('/')} className="text-violet-400 underline text-sm">
          Start new analysis
        </button>
      </div>
    )
  }

  const { report, ratios, loan_classification, specialist_findings } = results
  const sections = report?.sections || {}
  const riskRating = report?.overall_risk_rating || 'MEDIUM'

  return (
    <div className="min-h-screen bg-slate-900 flex flex-col">
      {/* Header */}
      <header className="px-8 py-4 border-b border-white/10 flex items-center justify-between bg-slate-950/60">
        <div className="flex items-center gap-3">
          <FileText size={18} className="text-violet-400" />
          <div>
            <span className="text-white font-semibold text-sm">Credit Memo</span>
            <span className="text-slate-500 text-xs ml-2">
              {loan_classification?.borrower_name}
            </span>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <RiskBadge rating={riskRating} />
          <span className="text-slate-500 text-xs">{loan_classification?.loan_type}</span>
          <button
            onClick={() => navigate('/')}
            className="text-slate-400 hover:text-white text-xs underline"
          >
            New Analysis
          </button>
        </div>
      </header>

      <div className="flex flex-1 overflow-hidden">
        {/* Left sidebar — report sections */}
        <aside className="w-56 border-r border-white/10 flex-shrink-0 overflow-y-auto bg-slate-950/40">
          <nav className="py-4">
            {Object.entries(SECTION_LABELS).map(([key, label]) => (
              <button
                key={key}
                onClick={() => setActiveSection(key)}
                className={`w-full text-left px-4 py-2.5 text-xs transition-colors ${
                  activeSection === key
                    ? 'bg-violet-600/20 text-violet-300 border-r-2 border-violet-500'
                    : 'text-slate-400 hover:text-white hover:bg-white/5'
                }`}
              >
                {label}
              </button>
            ))}
          </nav>
        </aside>

        {/* Center — report content */}
        <main className="flex-1 overflow-y-auto px-8 py-8">
          {/* Section text */}
          <div className="max-w-3xl">
            <h3 className="text-white font-bold text-xl mb-4">
              {SECTION_LABELS[activeSection]}
            </h3>
            <div className="prose prose-invert prose-sm max-w-none text-slate-300 whitespace-pre-wrap leading-relaxed">
              {sections[activeSection] || 'No content for this section.'}
            </div>
          </div>

          {/* Ratio cards — shown below financial performance */}
          {activeSection === '3_financial_performance' && ratios?.length > 0 && (
            <div className="mt-8 max-w-3xl">
              <h4 className="text-white font-semibold text-sm mb-4 uppercase tracking-wider">
                Financial Ratios
              </h4>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {ratios.map(ratio => (
                  <RatioCard key={ratio.ratio_name} ratio={ratio} />
                ))}
              </div>
            </div>
          )}

          {/* Green / Social claims table */}
          {activeSection === '7_specialist_findings' &&
            specialist_findings?.type === 'green' && (
              <div className="mt-8 max-w-3xl">
                <GreenClaimsTable
                  claims={specialist_findings.claims}
                  greenwashingRisk={specialist_findings.greenwashing_risk}
                  contradictions={specialist_findings.contradictions}
                />
              </div>
            )}
        </main>

        {/* Right — chat panel */}
        <aside className="w-80 flex-shrink-0 border-l border-white/10 flex flex-col bg-slate-950/40">
          <ChatInterface sessionId={sessionId} />
        </aside>
      </div>
    </div>
  )
}
