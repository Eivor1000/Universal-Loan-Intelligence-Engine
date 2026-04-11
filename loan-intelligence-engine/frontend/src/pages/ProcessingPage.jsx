import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import PipelineProgress from '../components/PipelineProgress'
import { API_BASE } from '../services/api'

const STAGES = [
  { id: 1, name: 'PDF Extraction' },
  { id: 2, name: 'Financial Data Extraction' },
  { id: 3, name: 'Loan Classification' },
  { id: 4, name: 'Ratio Engine & Benchmarking' },
  { id: 5, name: 'Specialist Verification' },
  { id: 6, name: 'Report Generation' },
]

export default function ProcessingPage({ sessionId }) {
  const navigate = useNavigate()
  const [stages, setStages] = useState(
    STAGES.map(s => ({ ...s, status: 'pending' }))
  )
  const [pipelineError, setPipelineError] = useState(null)

  useEffect(() => {
    if (!sessionId) return

    const evtSource = new EventSource(
      `${API_BASE}/pipeline/stream/${sessionId}`
    )

    evtSource.addEventListener('stage', e => {
      const data = JSON.parse(e.data)
      setStages(prev =>
        prev.map(s =>
          s.id === data.stage ? { ...s, status: data.status } : s
        )
      )
    })

    evtSource.addEventListener('complete', () => {
      evtSource.close()
      setTimeout(() => navigate('/report'), 800)
    })

    evtSource.addEventListener('error', e => {
      try {
        const data = JSON.parse(e.data)
        setPipelineError(data.message)
      } catch {
        setPipelineError('An unexpected error occurred during processing.')
      }
      evtSource.close()
    })

    evtSource.onerror = () => {
      if (evtSource.readyState === EventSource.CLOSED) return
      setPipelineError('Connection to server lost. Please try again.')
      evtSource.close()
    }

    return () => evtSource.close()
  }, [sessionId, navigate])

  const running = stages.find(s => s.status === 'running')
  const done = stages.every(s => s.status === 'done')

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-950 to-slate-900 flex flex-col items-center justify-center px-6 py-12">
      <div className="w-full max-w-lg">
        <div className="text-center mb-10">
          <h2 className="text-2xl font-bold text-white mb-2">
            {done ? 'Analysis Complete' : 'Analysing Documents'}
          </h2>
          <p className="text-slate-400 text-sm">
            {done
              ? 'Redirecting to your credit memo…'
              : running
              ? `Running: ${running.name}…`
              : 'Initialising pipeline…'}
          </p>
        </div>

        <PipelineProgress stages={stages} />

        {pipelineError && (
          <div className="mt-6 bg-red-500/10 border border-red-500/30 rounded-xl p-4 text-red-400 text-sm">
            <strong>Error:</strong> {pipelineError}
          </div>
        )}
      </div>
    </div>
  )
}
