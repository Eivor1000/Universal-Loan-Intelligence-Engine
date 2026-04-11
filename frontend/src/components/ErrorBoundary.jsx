import { Component } from 'react'
import { AlertTriangle } from 'lucide-react'

export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false, message: '' }
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, message: error?.message || 'An unexpected error occurred.' }
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen bg-slate-900 flex flex-col items-center justify-center px-6 gap-4">
          <AlertTriangle size={32} className="text-amber-400" />
          <h2 className="text-white font-semibold text-lg">Something went wrong</h2>
          <p className="text-slate-400 text-sm text-center max-w-sm">{this.state.message}</p>
          <button
            onClick={() => window.location.replace('/')}
            className="mt-2 text-violet-400 underline text-sm"
          >
            Return to upload
          </button>
        </div>
      )
    }
    return this.props.children
  }
}
