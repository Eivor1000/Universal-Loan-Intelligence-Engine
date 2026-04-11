import { useState } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import UploadPage from './pages/UploadPage'
import ProcessingPage from './pages/ProcessingPage'
import ReportPage from './pages/ReportPage'

export default function App() {
  const [sessionId, setSessionId] = useState(null)

  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<UploadPage onSession={setSessionId} />} />
        <Route
          path="/processing"
          element={
            sessionId
              ? <ProcessingPage sessionId={sessionId} />
              : <Navigate to="/" replace />
          }
        />
        <Route
          path="/report"
          element={
            sessionId
              ? <ReportPage sessionId={sessionId} />
              : <Navigate to="/" replace />
          }
        />
      </Routes>
    </BrowserRouter>
  )
}
