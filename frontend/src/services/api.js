import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
})

export async function uploadDocuments(files) {
  const formData = new FormData()
  files.forEach(f => formData.append('files', f))
  const { data } = await api.post('/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

export async function runPipeline(sessionId) {
  const { data } = await api.post('/pipeline/run', { session_id: sessionId }, {
    timeout: 180000,
  })
  return data
}

export async function sendChatMessage(sessionId, question) {
  const { data } = await api.post('/chat/query', {
    session_id: sessionId,
    question,
  })
  return data
}
