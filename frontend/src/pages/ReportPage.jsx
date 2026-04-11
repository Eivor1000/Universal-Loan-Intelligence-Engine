import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { FileText, ChevronRight, MessageSquare } from 'lucide-react'
import RiskBadge from '../components/RiskBadge'
import RatioCard from '../components/RatioCard'
import GreenClaimsTable from '../components/GreenClaimsTable'
import ChatInterface from '../components/ChatInterface'

export default function ReportPage({ sessionId, resultsKey }) {
  const navigate = useNavigate()
  const raw = sessionStorage.getItem(resultsKey)
  const results = raw ? JSON.parse(raw) : null

  const [activeIdx, setActiveIdx] = useState(0)
  const [chatOpen, setChatOpen] = useState(false)

  if (!results) {
    return (
      <div className="min-h-screen bg-slate-900 flex flex-col items-center justify-center gap-4">
        <p className="text-slate-400 text-sm">No report data found.</p>
        <button onClick={() => navigate('/')} className="text-violet-400 underline text-sm">
          Start new analysis
        </button>
      </div>
    )
  }

  const {
    overall_risk_rating,
    recommendation,
    loan_type,
    borrower_name,
    loan_amount,
    loan_currency,
    ratios = [],
    specialist_findings,
    report_sections = [],
  } = results

  const activeSection = report_sections[activeIdx] || null

  // Determine if the active section should show ratios or ESG table underneath
  const titleLower = (activeSection?.title || '').toLowerCase()
  const showRatios = ratios.length > 0 && (
    titleLower.includes('financial') || titleLower.includes('ratio')
  )
  const showEsg = specialist_findings && (
    titleLower.includes('esg') || titleLower.includes('specialist') || titleLower.includes('green')
  )

  return (
    <div className="min-h-screen bg-slate-900 flex flex-col">
      {/* Navbar */}
      <header className="px-6 py-4 border-b border-white/10 bg-slate-950/80 flex items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-7 h-7 rounded bg-violet-600 flex items-center justify-center flex-shrink-0">
            <FileText size={13} className="text-white" />
          </div>
          <div className="min-w-0">
            <span className="text-white font-semibold text-sm">Credit Memo</span>
            {borrower_name && (
              <span className="text-slate-400 text-xs ml-2 truncate">{borrower_name}</span>
            )}
          </div>
        </div>
        <div className="flex items-center gap-3 flex-shrink-0">
          {loan_type && (
            <span className="text-slate-500 text-xs hidden sm:block">{loan_type.replace(/_/g, ' ')}</span>
          )}
          {loan_amount && (
            <span className="text-slate-400 text-xs hidden sm:block font-mono">
              {loan_currency || 'GBP'} {(loan_amount / 1_000_000).toFixed(1)}M
            </span>
          )}
          <RiskBadge rating={overall_risk_rating} />
          <span className={`text-xs font-semibold px-2.5 py-1 rounded border ${
            recommendation === 'APPROVE'
              ? 'text-emerald-400 bg-emerald-500/10 border-emerald-500/30'
              : recommendation === 'DECLINE'
              ? 'text-red-400 bg-red-500/10 border-red-500/30'
              : 'text-amber-400 bg-amber-500/10 border-amber-500/30'
          }`}>
            {recommendation}
          </span>
          <button
            onClick={() => navigate('/')}
            className="text-slate-400 hover:text-white text-xs underline"
          >
            New Analysis
          </button>
          <button
            onClick={() => setChatOpen(o => !o)}
            className={`flex items-center gap-1.5 text-xs px-2.5 py-1 rounded border transition-colors ${
              chatOpen
                ? 'bg-violet-600/20 text-violet-300 border-violet-500/40'
                : 'text-slate-400 border-white/10 hover:text-white hover:border-white/20'
            }`}
          >
            <MessageSquare size={12} />
            Q&amp;A
          </button>
        </div>
      </header>

      <div className="flex flex-1 overflow-hidden">
        {/* Sidebar — section nav */}
        <aside className="w-52 border-r border-white/10 flex-shrink-0 overflow-y-auto bg-slate-950/40">
          <nav className="py-3">
            {report_sections.map((sec, idx) => (
              <button
                key={idx}
                onClick={() => setActiveIdx(idx)}
                className={`w-full text-left px-4 py-2.5 text-xs flex items-center gap-2 transition-colors ${
                  activeIdx === idx
                    ? 'bg-violet-600/20 text-violet-300 border-r-2 border-violet-500'
                    : 'text-slate-400 hover:text-white hover:bg-white/5'
                }`}
              >
                <ChevronRight
                  size={10}
                  className={activeIdx === idx ? 'text-violet-400' : 'text-slate-600'}
                />
                {sec.title}
              </button>
            ))}
          </nav>

          {/* Ratio summary in sidebar */}
          {ratios.length > 0 && (
            <div className="px-4 py-3 border-t border-white/10">
              <p className="text-slate-500 text-[10px] uppercase tracking-wider mb-2">Ratio Flags</p>
              <div className="space-y-1">
                {[
                  { key: 'RED_FLAG', label: 'Red Flags', color: 'text-red-400' },
                  { key: 'WATCH',    label: 'Watches',   color: 'text-amber-400' },
                  { key: 'ACCEPTABLE', label: 'OK',      color: 'text-emerald-400' },
                ].map(({ key, label, color }) => {
                  const count = ratios.filter(r => r.risk_flag === key).length
                  return count > 0 ? (
                    <div key={key} className="flex items-center justify-between">
                      <span className={`text-[10px] ${color}`}>{label}</span>
                      <span className={`text-[10px] font-mono font-bold ${color}`}>{count}</span>
                    </div>
                  ) : null
                })}
              </div>
            </div>
          )}
        </aside>

        {/* Main content */}
        <main className="flex-1 overflow-y-auto px-8 py-8 max-w-4xl fade-in">
          {activeSection ? (
            <>
              <h3 className="text-white font-bold text-xl mb-5">{activeSection.title}</h3>
              <div className="prose prose-invert prose-sm max-w-none text-slate-300 whitespace-pre-wrap leading-relaxed">
                {activeSection.content}
              </div>

              {/* Ratio cards under financial / ratio sections */}
              {showRatios && (
                <div className="mt-8">
                  <h4 className="text-white font-semibold text-sm uppercase tracking-wider mb-4">
                    Financial Ratios ({ratios.length})
                  </h4>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    {ratios.map((ratio, i) => (
                      <RatioCard key={i} ratio={ratio} />
                    ))}
                  </div>
                </div>
              )}

              {/* ESG claims under specialist section */}
              {showEsg && (
                <div className="mt-8">
                  <GreenClaimsTable findings={specialist_findings} />
                </div>
              )}
            </>
          ) : (
            <p className="text-slate-500 text-sm">Select a section from the sidebar.</p>
          )}
        </main>

        {/* Right — chat panel */}
        {chatOpen && (
          <aside className="w-80 flex-shrink-0 border-l border-white/10 flex flex-col bg-slate-950/50">
            <ChatInterface sessionId={sessionId} onClose={() => setChatOpen(false)} />
          </aside>
        )}
      </div>
    </div>
  )
}
