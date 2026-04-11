import { useNavigate } from 'react-router-dom'
import { FileText } from 'lucide-react'

export default function ReportPage({ sessionId, resultsKey }) {
  const navigate = useNavigate()
  const raw = sessionStorage.getItem(resultsKey)
  const results = raw ? JSON.parse(raw) : null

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

  return (
    <div className="min-h-screen bg-slate-900 flex flex-col items-center justify-center px-6 py-12">
      <div className="flex items-center gap-3 mb-6">
        <FileText size={20} className="text-violet-400" />
        <h2 className="text-white font-bold text-xl">Report ready</h2>
      </div>
      <p className="text-slate-400 text-sm mb-2">
        Risk: <strong className="text-white">{results.overall_risk_rating}</strong>
        &nbsp;|&nbsp;
        Recommendation: <strong className="text-white">{results.recommendation}</strong>
      </p>
      <button onClick={() => navigate('/')} className="mt-6 text-violet-400 underline text-sm">
        New analysis
      </button>
    </div>
  )
}
