import { useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { Upload, FileText, AlertCircle } from 'lucide-react'
import DocumentDropzone from '../components/DocumentDropzone'
import { uploadDocuments } from '../services/api'

const SLOTS = [
  {
    id: 'financial_statements',
    label: 'Financial Statements',
    description: 'Annual report PDFs — up to 3 years',
    required: true,
    multiple: true,
  },
  {
    id: 'loan_agreement',
    label: 'Loan Agreement',
    description: 'Loan / facility agreement PDF (required)',
    required: true,
    multiple: false,
  },
  {
    id: 'supporting_doc',
    label: 'Supporting Document',
    description: 'ESG report, valuation report, etc. (optional)',
    required: false,
    multiple: false,
  },
]

export default function UploadPage({ onSession }) {
  const navigate = useNavigate()
  const [files, setFiles] = useState({
    financial_statements: [],
    loan_agreement: [],
    supporting_doc: [],
  })
  const [error, setError] = useState(null)
  const [uploading, setUploading] = useState(false)

  const handleDrop = useCallback((slotId, newFiles) => {
    setFiles(prev => ({
      ...prev,
      [slotId]: SLOTS.find(s => s.id === slotId)?.multiple
        ? [...prev[slotId], ...newFiles]
        : [newFiles[0]],
    }))
  }, [])

  const removeFile = useCallback((slotId, index) => {
    setFiles(prev => ({
      ...prev,
      [slotId]: prev[slotId].filter((_, i) => i !== index),
    }))
  }, [])

  const allFiles = [
    ...files.financial_statements.map(f => ({ file: f, category: 'financial_statements' })),
    ...files.loan_agreement.map(f => ({ file: f, category: 'loan_agreement' })),
    ...files.supporting_doc.map(f => ({ file: f, category: 'supporting_doc' })),
  ]

  const canSubmit = files.financial_statements.length > 0 && files.loan_agreement.length > 0

  const handleSubmit = async () => {
    if (!canSubmit || uploading) return
    setError(null)
    setUploading(true)
    try {
      const data = await uploadDocuments(allFiles)
      onSession(data.session_id)
      navigate('/processing')
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Upload failed. Please try again.')
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-950 to-slate-900 flex flex-col">
      {/* Navbar */}
      <header className="px-8 py-5 border-b border-white/10">
        <div className="max-w-5xl mx-auto flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-violet-600 flex items-center justify-center">
            <FileText size={15} className="text-white" />
          </div>
          <div>
            <h1 className="text-white font-semibold text-base leading-none">
              Loan Intelligence Engine
            </h1>
            <p className="text-slate-400 text-xs mt-0.5">NatWest Group — Credit Analysis Platform</p>
          </div>
        </div>
      </header>

      {/* Main */}
      <main className="flex-1 flex flex-col items-center justify-center px-6 py-12">
        <div className="w-full max-w-3xl">
          <div className="text-center mb-10 fade-in">
            <h2 className="text-3xl font-bold text-white mb-3">Upload Loan Documents</h2>
            <p className="text-slate-400 max-w-xl mx-auto text-sm leading-relaxed">
              Upload financial statements, the loan agreement, and any supporting documents.
              The AI will run a full credit assessment in under 90 seconds.
            </p>
          </div>

          <div className="space-y-4">
            {SLOTS.map(slot => (
              <DocumentDropzone
                key={slot.id}
                slot={slot}
                files={files[slot.id]}
                onDrop={handleDrop}
                onRemove={removeFile}
              />
            ))}
          </div>

          {error && (
            <div className="mt-4 flex items-center gap-2 text-red-400 bg-red-400/10 border border-red-500/20 rounded-lg px-4 py-3">
              <AlertCircle size={15} className="flex-shrink-0" />
              <span className="text-sm">{error}</span>
            </div>
          )}

          <button
            onClick={handleSubmit}
            disabled={!canSubmit || uploading}
            className={`mt-8 w-full flex items-center justify-center gap-2 py-3.5 rounded-xl font-semibold text-sm transition-all ${
              canSubmit && !uploading
                ? 'bg-violet-600 hover:bg-violet-500 text-white shadow-lg shadow-violet-900/50 cursor-pointer'
                : 'bg-slate-700 text-slate-500 cursor-not-allowed'
            }`}
          >
            {uploading ? (
              <>
                <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                Uploading...
              </>
            ) : (
              <>
                <Upload size={16} />
                Run Analysis
              </>
            )}
          </button>

          {!canSubmit && (
            <p className="text-center text-slate-500 text-xs mt-3">
              Financial Statements and Loan Agreement are both required to proceed.
            </p>
          )}
        </div>
      </main>
    </div>
  )
}
