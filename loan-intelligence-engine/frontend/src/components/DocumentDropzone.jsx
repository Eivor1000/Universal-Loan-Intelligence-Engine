import { useCallback, useRef, useState } from 'react'
import { Upload, X, FileText } from 'lucide-react'

export default function DocumentDropzone({ slot, files, onDrop, onRemove }) {
  const inputRef = useRef(null)
  const [draggingOver, setDraggingOver] = useState(false)

  const handleFiles = useCallback(
    rawFiles => {
      const pdfFiles = Array.from(rawFiles).filter(
        f => f.type === 'application/pdf' || f.name.endsWith('.pdf')
      )
      if (pdfFiles.length > 0) onDrop(slot.id, pdfFiles)
    },
    [onDrop, slot.id]
  )

  const onDragOver = e => {
    e.preventDefault()
    setDraggingOver(true)
  }
  const onDragLeave = () => setDraggingOver(false)
  const onDropEvent = e => {
    e.preventDefault()
    setDraggingOver(false)
    handleFiles(e.dataTransfer.files)
  }

  const hasFiles = files.length > 0
  const isMissing = slot.required && !hasFiles

  return (
    <div
      className={`rounded-xl border transition-all ${
        draggingOver
          ? 'border-violet-400 bg-violet-500/10'
          : isMissing
          ? 'border-slate-700 bg-slate-800/40'
          : 'border-emerald-600/50 bg-emerald-950/20'
      }`}
    >
      <div className="flex items-start gap-4 p-4">
        {/* Icon */}
        <div
          className={`mt-0.5 w-9 h-9 rounded-lg flex items-center justify-center flex-shrink-0 ${
            hasFiles ? 'bg-emerald-600/20' : 'bg-slate-700'
          }`}
        >
          <FileText
            size={16}
            className={hasFiles ? 'text-emerald-400' : 'text-slate-400'}
          />
        </div>

        {/* Info */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <span className="text-white text-sm font-medium">{slot.label}</span>
            {slot.required && (
              <span className="text-[10px] text-violet-400 bg-violet-400/10 px-1.5 py-0.5 rounded font-medium">
                Required
              </span>
            )}
          </div>
          <p className="text-slate-500 text-xs mt-0.5">{slot.description}</p>

          {/* File list */}
          {files.length > 0 && (
            <ul className="mt-2 space-y-1">
              {files.map((f, i) => (
                <li key={i} className="flex items-center gap-2 text-xs text-slate-300">
                  <span className="flex-1 truncate">{f.name}</span>
                  <span className="text-slate-500 flex-shrink-0">
                    {(f.size / 1024).toFixed(0)} KB
                  </span>
                  <button
                    onClick={() => onRemove(slot.id, i)}
                    className="text-slate-500 hover:text-red-400 transition-colors"
                  >
                    <X size={12} />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>

        {/* Drop zone */}
        <div
          onDragOver={onDragOver}
          onDragLeave={onDragLeave}
          onDrop={onDropEvent}
          onClick={() => inputRef.current?.click()}
          className="flex-shrink-0 w-28 h-16 border border-dashed border-slate-600 rounded-lg flex flex-col items-center justify-center cursor-pointer hover:border-violet-500 hover:bg-violet-500/5 transition-all"
        >
          <Upload size={14} className="text-slate-500 mb-1" />
          <span className="text-slate-500 text-[10px] text-center leading-tight">
            Drop PDF<br />or click
          </span>
          <input
            ref={inputRef}
            type="file"
            accept=".pdf,application/pdf"
            multiple={slot.multiple}
            className="hidden"
            onChange={e => handleFiles(e.target.files)}
          />
        </div>
      </div>
    </div>
  )
}
