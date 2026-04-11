import { useState, useRef, useEffect } from 'react'
import { Send, MessageSquare, BookOpen } from 'lucide-react'
import { sendChatMessage } from '../services/api'

export default function ChatInterface({ sessionId }) {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const send = async () => {
    const question = input.trim()
    if (!question || loading) return

    setInput('')
    const userMsg = { role: 'user', content: question }
    setMessages(prev => [...prev, userMsg])
    setLoading(true)

    try {
      const history = messages.map(m => ({ role: m.role, content: m.content }))
      const result = await sendChatMessage(sessionId, question, history)
      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: result.answer,
          sources: result.sources,
        },
      ])
    } catch {
      setMessages(prev => [
        ...prev,
        { role: 'assistant', content: 'An error occurred. Please try again.', sources: [] },
      ])
    } finally {
      setLoading(false)
    }
  }

  const handleKey = e => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      send()
    }
  }

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="px-4 py-3 border-b border-white/10 flex items-center gap-2">
        <MessageSquare size={14} className="text-violet-400" />
        <span className="text-white text-sm font-semibold">Document Q&amp;A</span>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-4 py-4 space-y-4">
        {messages.length === 0 && (
          <div className="text-center text-slate-600 text-xs mt-8">
            <BookOpen size={24} className="mx-auto mb-2 opacity-50" />
            <p>Ask anything about the uploaded documents.</p>
            <p className="mt-1">Answers are grounded exclusively in the uploaded content.</p>
          </div>
        )}
        {messages.map((msg, i) => (
          <div
            key={i}
            className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}
          >
            <div
              className={`max-w-[90%] rounded-xl px-3 py-2 text-xs leading-relaxed ${
                msg.role === 'user'
                  ? 'bg-violet-600 text-white'
                  : 'bg-slate-800 text-slate-300'
              }`}
            >
              {msg.content}
            </div>
            {msg.sources?.length > 0 && (
              <div className="mt-1 flex flex-wrap gap-1">
                {[...new Map(msg.sources.map(s => [s.source + s.page, s])).values()].map((s, j) => (
                  <span
                    key={j}
                    className="text-[9px] bg-slate-700 text-slate-400 px-1.5 py-0.5 rounded"
                  >
                    {s.source} p.{s.page}
                  </span>
                ))}
              </div>
            )}
          </div>
        ))}
        {loading && (
          <div className="flex items-start">
            <div className="bg-slate-800 rounded-xl px-3 py-2">
              <span className="flex gap-1">
                {[0, 1, 2].map(i => (
                  <span
                    key={i}
                    className="w-1 h-1 bg-slate-500 rounded-full animate-bounce"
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
      <div className="px-3 py-3 border-t border-white/10">
        <div className="flex items-end gap-2">
          <textarea
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={handleKey}
            placeholder="Ask about the documents…"
            rows={2}
            className="flex-1 bg-slate-800 text-white text-xs rounded-lg px-3 py-2 resize-none outline-none placeholder-slate-600 focus:ring-1 focus:ring-violet-500 leading-relaxed"
          />
          <button
            onClick={send}
            disabled={!input.trim() || loading}
            className={`w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 transition-colors ${
              input.trim() && !loading
                ? 'bg-violet-600 hover:bg-violet-500 text-white'
                : 'bg-slate-700 text-slate-600 cursor-not-allowed'
            }`}
          >
            <Send size={13} />
          </button>
        </div>
      </div>
    </div>
  )
}
