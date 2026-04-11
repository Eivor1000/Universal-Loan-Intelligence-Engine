import { useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { Loader2 } from 'lucide-react'
import { runPipeline } from '../services/api'

const STEPS = [
  'PDF Extraction',
  'Financial Data Extraction',
  'Loan Classification',
  'Ratio Engine & Benchmarking',
  'Specialist Verification',
  'Report Generation',
]

export default function ProcessingPage({ sessionId, resultsKey }) {
  const navigate = useNavigate()

  useEffect(() => {
    if (!sessionId) return
    runPipeline(sessionId)
      .then(data => {
        sessionStorage.setItem(resultsKey, JSON.stringify(data))
        navigate('/report')
      })
      .catch(() => navigate('/'))
  }, [sessionId, resultsKey, navigate])

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-950 to-slate-900 flex flex-col items-center justify-center px-6 py-12">
      <div className="w-full max-w-lg text-center mb-10">
        <h2 className="text-2xl font-bold text-white mb-2">Analysing Documents</h2>
        <p className="text-slate-400 text-sm">Running full credit assessment — this takes up to 90 seconds...</p>
      </div>
      <div className="w-full max-w-lg space-y-3">
        {STEPS.map((step, i) => (
          <div key={i} className="flex items-center gap-4 p-4 rounded-xl border border-white/5 bg-slate-800/50">
            <Loader2 size={16} className="text-violet-400 animate-spin flex-shrink-0" />
            <span className="text-slate-300 text-sm">{step}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
