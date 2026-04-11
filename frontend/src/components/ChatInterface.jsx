import { useState, useRef, useEffect, useCallback } from 'react'
import { Send, MessageSquare, BookOpen, X } from 'lucide-react'
import { sendChatMessage } from '../services/api'

export default function ChatInterface({ sessionId, onClose }) {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const bottomRef = useRef(null)
  const textareaRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const send = useCallback(async () => {
    const question = input.trim()
    if (!question || loading) return
    setInput('')
    setMessages(prev => [...prev, { role: 'user', content: question }])
    setLoading(true)
    try {
      const result = await sendChatMessage(sessionId, question)
      setMessages(prev => [
        ...prev,
        { role: 'assistant', content: result.answer, sources: result.sources || [] },
      ])
    } catch {
      setMessages(prev => [
        ...prev,
        { role: 'assistant', content: 'Sorry, something went wrong. Please try again.', sources: [] },
      ])
    } finally {
      setLoading(false)
    }
  }, [input, loading, sessionId])

  const handleKey = e => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      send()
    }
  }

  // Deduplicate sources by file+page
  const dedupSources = sources =>
    [...new Map(sources.map(s => [`${s.source}:${s.page}`, s])).values()]

  const STARTERS = [
    'What is the loan amount?',
    'What are the main financial risks?',
    'Summarise the ESG commitments.',
  ]

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="px-4 py-3 border-b border-white/10 flex items-center gap-2 flex-shrink-0">
        <MessageSquare size={14} className="text-violet-400" />
        <span className="text-white text-sm font-semibold flex-1">Document Q&amp;A</span>
        {onClose && (
          <button
            onClick={onClose}
            className="text-slate-500 hover:text-white transition-colors"
          >
            <X size={14} />
          </button>
        )}
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-4 py-4 space-y-4 min-h-0">
        {messages.length === 0 && (
          <div className="text-center mt-6">
            <BookOpen size={22} className="mx-auto mb-2 text-slate-600" />
            <p className="text-slate-600 text-xs mb-4">
              Ask anything about the uploaded documents.
            </p>
            <div className="space-y-2">
              {STARTERS.map((q, i) => (
                <button
                  key={i}
                  onClick={() => { setInput(q); textareaRef.current?.focus() }}
                  className="w-full text-left text-[11px] text-slate-400 bg-slate-800/60 hover:bg-slate-700/60 border border-white/5 hover:border-violet-500/30 rounded-lg px-3 py-2 transition-all"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg, i) => (
          <div key={i} className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}>
            <div
              className={`max-w-[92%] rounded-xl px-3 py-2.5 text-xs leading-relaxed ${
                msg.role === 'user'
                  ? 'bg-violet-600 text-white'
                  : 'bg-slate-800 text-slate-200'
              }`}
            >
              {msg.content}
            </div>

            {/* Source citations */}
            {msg.sources?.length > 0 && (
              <div className="mt-1.5 flex flex-wrap gap-1 max-w-[92%]">
                {dedupSources(msg.sources).map((s, j) => (
                  <span
                    key={j}
                    className="text-[9px] bg-slate-700/80 text-slate-400 border border-white/5 px-1.5 py-0.5 rounded"
                  >
                    {s.source} p.{s.page}
                  </span>
                ))}
              </div>
            )}
          </div>
        ))}

        {/* Typing indicator */}
        {loading && (
          <div className="flex items-start">
            <div className="bg-slate-800 rounded-xl px-3 py-2.5">
              <span className="flex gap-1">
                {[0, 1, 2].map(i => (
                  <span
                    key={i}
                    className="w-1.5 h-1.5 bg-violet-500 rounded-full animate-bounce"
                    style={{ animationDelay: `${i * 150}ms` }}
                  />
                ))}
              </span>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className="px-3 py-3 border-t border-white/10 flex-shrink-0">
        <div className="flex items-end gap-2">
          <textarea
            ref={textareaRef}
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={handleKey}
            placeholder="Ask about the documents..."
            rows={2}
            className="flex-1 bg-slate-800 text-white text-xs rounded-lg px-3 py-2 resize-none outline-none placeholder-slate-600 focus:ring-1 focus:ring-violet-500 leading-relaxed"
          />
          <button
            onClick={send}
            disabled={!input.trim() || loading}
            className={`w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 transition-colors ${
              input.trim() && !loading
                ? 'bg-violet-600 hover:bg-violet-500 text-white cursor-pointer'
                : 'bg-slate-700 text-slate-600 cursor-not-allowed'
            }`}
          >
            <Send size={13} />
          </button>
        </div>
        <p className="text-slate-600 text-[9px] mt-1.5 text-center">
          Answers are grounded exclusively in the uploaded documents.
        </p>
      </div>
    </div>
  )
}
