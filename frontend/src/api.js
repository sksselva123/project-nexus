// Base URL of the FastAPI backend. Locally Vite proxies /api to
// localhost:8000 (see vite.config.js), so this stays empty. On Vercel the
// frontend and backend are separate projects, so set
// VITE_API_URL=https://<your-backend>.vercel.app in the frontend project.
const API_BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')

function getToken() {
  return localStorage.getItem('nexus_token')
}

export async function apiFetch(path, options = {}) {
  const headers = { ...(options.headers || {}) }
  const token = getToken()
  if (token) headers['Authorization'] = `Bearer ${token}`
  const isFormData = options.body instanceof FormData
  if (!isFormData && options.body && typeof options.body === 'object') {
    headers['Content-Type'] = 'application/json'
    options.body = JSON.stringify(options.body)
  }
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers })
  if (res.status === 401) {
    localStorage.removeItem('nexus_token')
    if (window.location.pathname !== '/login') window.location.href = '/login'
  }
  const text = await res.text()
  let data = null
  try {
    data = text ? JSON.parse(text) : null
  } catch {
    data = text
  }
  if (!res.ok) {
    const msg = (data && data.detail) || (data && data.message) || `Request failed (${res.status})`
    throw new Error(typeof msg === 'string' ? msg : JSON.stringify(msg))
  }
  return data
}

export const auth = {
  async login(email, password) {
    const data = await apiFetch('/api/auth/login', { method: 'POST', body: { email, password } })
    if (data.token) localStorage.setItem('nexus_token', data.token)
    return data
  },
  async register(email, name, password) {
    const data = await apiFetch('/api/auth/register', { method: 'POST', body: { email, name, password } })
    if (data.token) localStorage.setItem('nexus_token', data.token)
    return data
  },
  async me() {
    return apiFetch('/api/auth/me')
  },
  async logout() {
    try {
      await apiFetch('/api/auth/logout', { method: 'POST' })
    } catch {
      // ignore logout errors
    }
    localStorage.removeItem('nexus_token')
  },
  isLoggedIn() {
    return Boolean(getToken())
  },
}

export async function login(email, password) {
  return auth.login(email, password)
}
export async function register(email, name, password) {
  return auth.register(email, name, password)
}
export async function me() {
  return auth.me()
}
export async function logout() {
  return auth.logout()
}

export async function getStats() {
  return apiFetch('/api/dashboard/stats')
}
export async function getActivity() {
  const stats = await apiFetch('/api/dashboard/stats')
  return stats.recent_activity || []
}
export async function listTasks() {
  return apiFetch('/api/tasks')
}
export async function createTask(goal) {
  return apiFetch('/api/tasks', { method: 'POST', body: { goal } })
}
export async function getTask(id) {
  return apiFetch(`/api/tasks/${id}`)
}
export async function runTask(id) {
  return apiFetch(`/api/tasks/${id}/run`, { method: 'POST' })
}
export async function approveTask(id) {
  return apiFetch(`/api/tasks/${id}/approve`, { method: 'POST' })
}
export async function rejectTask(id) {
  return apiFetch(`/api/tasks/${id}/reject`, { method: 'POST' })
}
export async function listAgents() {
  return apiFetch('/api/agents')
}
export async function listMemory() {
  return apiFetch('/api/memory')
}
export async function setMemory(key, value) {
  return apiFetch('/api/memory', { method: 'POST', body: { key, value } })
}
export async function listFiles() {
  return apiFetch('/api/files')
}
export async function uploadFile(file) {
  const form = new FormData()
  form.append('file', file)
  return apiFetch('/api/files/upload', { method: 'POST', body: form })
}
export async function deleteFile(id) {
  return apiFetch(`/api/files/${id}`, { method: 'DELETE' })
}
export async function analyzeFile(id) {
  return apiFetch(`/api/files/${id}/analyze`, { method: 'POST' })
}
export async function summarizeFile(id) {
  return apiFetch(`/api/files/${id}/summarize`, { method: 'POST' })
}
export async function listReports() {
  return apiFetch('/api/reports')
}
export async function downloadReport(id) {
  const token = getToken()
  const res = await fetch(`${API_BASE}/api/reports/${id}/download`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  })
  if (!res.ok) throw new Error(`Download failed (${res.status})`)
  const blob = await res.blob()
  return URL.createObjectURL(blob)
}
export async function downloadFile(id) {
  const token = getToken()
  const res = await fetch(`${API_BASE}/api/files/${id}/download`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  })
  if (!res.ok) throw new Error(`Download failed (${res.status})`)
  const blob = await res.blob()
  return URL.createObjectURL(blob)
}
export async function calculator(expression) {
  return apiFetch('/api/tools/calculator', { method: 'POST', body: { expression } })
}
export async function summarizeText(text) {
  return apiFetch('/api/tools/summarize', { method: 'POST', body: { text } })
}
export async function csvAnalyze(file) {
  const form = new FormData()
  form.append('file', file)
  return apiFetch('/api/tools/csv-analyze', { method: 'POST', body: form })
}
export async function llmStatus() {
  return apiFetch('/api/llm/status')
}
export async function health() {
  return apiFetch('/api/health')
}
