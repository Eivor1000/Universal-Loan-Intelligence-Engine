import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { AlertCircle, FileText } from 'lucide-react'
import PipelineProgress from '../components/PipelineProgress'
import { runPipeline } from '../services/api'

const STAGE_DEFS = [
  { id: 1, name: 'PDF Extraction' },
  { id: 2, name: 'Financial Data Extraction' },
  { id: 3, name: 'Loan Classification' },
  { id: 4, name: 'Ratio Engine & Benchmarking' },
  { id: 5, name: 'Specialist Verification' },
  { id: 6, name: 'Report Generation' },
]

// Advance a fake step every ~13 s so all 6 steps fill in ~78 s
const STEP_INTERVAL_MS = 13000

export default function ProcessingPage({ sessionId, resultsKey }) {
  const navigate = useNavigate()
  const [stages, setStages] = useState(STAGE_DEFS.map(s => ({ ...s, status: 'pending' })))
  const [error, setError] = useState(null)
  const currentStep = useRef(0)
  const timerRef = useRef(null)
  const doneRef = useRef(false)

  // Animate steps forward while pipeline runs in background
  const advanceStep = () => {
    setStages(prev => {
      const next = [...prev]
      const idx = currentStep.current
      if (idx < next.length) {
        if (idx > 0) next[idx - 1] = { ...next[idx - 1], status: 'done' }
        next[idx] = { ...next[idx], status: 'running' }
        currentStep.current = idx + 1
      }
      return next
    })
  }

  useEffect(() => {
    if (!sessionId) return

    // Start the step ticker
    advanceStep()
    timerRef.current = setInterval(() => {
      if (currentStep.current < STAGE_DEFS.length) {
        advanceStep()
      } else {
        clearInterval(timerRef.current)
      }
    }, STEP_INTERVAL_MS)

    // Run pipeline
    runPipeline(sessionId)
      .then(data => {
        if (doneRef.current) return
        doneRef.current = true
        clearInterval(timerRef.current)
        // Mark all done
        setStages(STAGE_DEFS.map(s => ({ ...s, status: 'done' })))
        sessionStorage.setItem(resultsKey, JSON.stringify(data))
        setTimeout(() => navigate('/report'), 600)
      })
      .catch(err => {
        if (doneRef.current) return
        doneRef.current = true
        clearInterval(timerRef.current)
        setError(err.response?.data?.detail || err.message || 'Pipeline failed.')
      })

    return () => clearInterval(timerRef.current)
  }, [sessionId, resultsKey, navigate])

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-950 to-slate-900 flex flex-col">
      {/* Navbar */}
      <header className="px-8 py-5 border-b border-white/10">
        <div className="max-w-5xl mx-auto flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-violet-600 flex items-center justify-center">
            <FileText size={15} className="text-white" />
          </div>
          <div>
            <h1 className="text-white font-semibold text-base leading-none">Loan Intelligence Engine</h1>
            <p className="text-slate-400 text-xs mt-0.5">NatWest Group — Credit Analysis Platform</p>
          </div>
        </div>
      </header>

      <main className="flex-1 flex flex-col items-center justify-center px-6 py-12">
        <div className="w-full max-w-lg">
          <div className="text-center mb-10">
            <h2 className="text-2xl font-bold text-white mb-2">Analysing Documents</h2>
            <p className="text-slate-400 text-sm">
              Running full credit assessment — this takes up to 90 seconds.
            </p>
          </div>

          <PipelineProgress stages={stages} />

          {error && (
            <div className="mt-6 flex items-start gap-3 bg-red-500/10 border border-red-500/30 rounded-xl p-4 text-red-400 text-sm">
              <AlertCircle size={16} className="flex-shrink-0 mt-0.5" />
              <div>
                <p className="font-semibold">Pipeline failed</p>
                <p className="text-red-300 text-xs mt-1">{error}</p>
                <button
                  onClick={() => navigate('/')}
                  className="mt-3 text-violet-400 underline text-xs"
                >
                  Start new analysis
                </button>
              </div>
            </div>
          )}
        </div>
      </main>
    </div>
  )
}
