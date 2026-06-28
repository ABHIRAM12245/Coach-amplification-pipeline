/**
 * API client — thin Axios wrapper.
 *
 * All backend communication goes through here.
 * If we ever move the API to a different host, change BASE_URL once.
 */
import axios from 'axios'

// In development Vite proxies /api → http://localhost:8000
// In production set VITE_API_URL in the environment
const BASE_URL = import.meta.env.VITE_API_URL || ''

const http = axios.create({
  baseURL: BASE_URL,
  timeout: 30_000,  // 30s — uploads use their own timeout
})

// ── API calls ────────────────────────────────────────────────────────────────

/**
 * Upload a video file. Returns { session_id, message, status }.
 * Uses a long timeout (15 min) for large files.
 */
export async function uploadVideo(file, onProgress) {
  const form = new FormData()
  form.append('file', file)

  const res = await http.post('/api/upload', form, {
    timeout: 15 * 60 * 1000,
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: (evt) => {
      if (onProgress && evt.total) {
        onProgress(Math.round((evt.loaded / evt.total) * 100))
      }
    },
  })
  return res.data
}

/**
 * Poll session status. Returns the full Session object.
 */
export async function getSession(sessionId) {
  const res = await http.get(`/api/sessions/${sessionId}`)
  return res.data
}

/**
 * Build a download URL for a given file type.
 * file_type: 'reel' | 'transcript' | 'summary' | 'timestamps'
 */
export function downloadUrl(sessionId, fileType) {
  return `${BASE_URL}/api/sessions/${sessionId}/download/${fileType}`
}

/** Check that the API server is reachable. */
export async function healthCheck() {
  const res = await http.get('/api/health')
  return res.data
}
