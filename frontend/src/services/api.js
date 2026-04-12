import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
})

export async function uploadDocuments(categorisedFiles) {
  const formData = new FormData()
  const categories = []
  for (const { file, category } of categorisedFiles) {
    formData.append('files', file)
    categories.push(category)
  }
  formData.append('categories', JSON.stringify(categories))
  const { data } = await api.post('/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

export async function runPipeline(sessionId) {
  const { data } = await api.post('/pipeline/run', { session_id: sessionId }, {
    timeout: 600000,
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
