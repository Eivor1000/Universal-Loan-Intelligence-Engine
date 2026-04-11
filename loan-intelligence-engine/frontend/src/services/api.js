import axios from 'axios'

export const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000/api'

const api = axios.create({ baseURL: API_BASE })

export async function uploadDocuments(files) {
  const formData = new FormData()
  files.forEach(f => formData.append('files', f))
  const { data } = await api.post('/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

export async function fetchResults(sessionId) {
  const { data } = await api.get(`/pipeline/results/${sessionId}`)
  return data
}

export async function sendChatMessage(sessionId, question, conversationHistory = []) {
  const { data } = await api.post('/chat', {
    session_id: sessionId,
    question,
    conversation_history: conversationHistory,
  })
  return data
}
