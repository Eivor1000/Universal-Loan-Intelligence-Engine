import { useState } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import UploadPage from './pages/UploadPage'
import ProcessingPage from './pages/ProcessingPage'
import ReportPage from './pages/ReportPage'
import ErrorBoundary from './components/ErrorBoundary'

const SESSION_KEY = 'lie_session_id'
const RESULTS_KEY = 'lie_results'

export default function App() {
  const [sessionId, setSessionId] = useState(
    () => sessionStorage.getItem(SESSION_KEY) || null
  )

  const handleSession = (id) => {
    sessionStorage.setItem(SESSION_KEY, id)
    setSessionId(id)
  }

  return (
    <ErrorBoundary>
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<UploadPage onSession={handleSession} />} />
        <Route
          path="/processing"
          element={
            sessionId
              ? <ProcessingPage sessionId={sessionId} resultsKey={RESULTS_KEY} />
              : <Navigate to="/" replace />
          }
        />
        <Route
          path="/report"
          element={
            sessionId
              ? <ReportPage sessionId={sessionId} resultsKey={RESULTS_KEY} />
              : <Navigate to="/" replace />
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
    </ErrorBoundary>
  )
}
