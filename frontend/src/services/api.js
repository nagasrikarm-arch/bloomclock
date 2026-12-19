const configuredBase = import.meta.env.VITE_API_BASE_URL?.trim()
export const API_BASE_URL = (configuredBase || '/api').replace(/\/+$/, '')
let csrfToken = ''
export const setCsrfToken = (value) => { csrfToken = value || '' }

function messageFromDetail(detail) {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail.map((item) => {
      const field = Array.isArray(item.loc) ? item.loc.slice(1).join('.') : ''
      return `${field ? `${field}: ` : ''}${item.msg || 'Invalid value'}`
    }).join(' ')
  }
  if (detail && typeof detail === 'object') return detail.message || detail.msg || 'The server rejected the request.'
  return ''
}

export async function api(path, options = {}) {
  const normalizedPath = path.startsWith('/') ? path : `/${path}`
  let response
  try {
    response = await fetch(`${API_BASE_URL}${normalizedPath}`, {
      ...options,
      credentials: 'include',
      headers: {
        ...(options.body ? { 'Content-Type': 'application/json' } : {}),
        ...(csrfToken && options.method && options.method !== 'GET' ? { 'X-CSRF-Token': csrfToken } : {}),
        ...options.headers,
      },
    })
  } catch {
    throw new Error(`Could not reach BloomClock at ${API_BASE_URL}. Check that the FastAPI backend is running and the API URL is correct.`)
  }

  const raw = await response.text()
  let data = {}
  if (raw) {
    try { data = JSON.parse(raw) } catch { data = { detail: raw } }
  }
  if (!response.ok) {
    if (response.status === 401 && !/^\/auth\/(session|login|register)$/.test(normalizedPath)) {
      window.dispatchEvent(new Event('bloomclock:unauthorized'))
    }
    if ([502, 504].includes(response.status) || /^\s*</.test(raw)) {
      throw new Error(`Could not reach FastAPI through the configured API URL (HTTP ${response.status}). Check that the backend is running and the API URL is correct.`)
    }
    const detail = messageFromDetail(data.detail)
    throw new Error(detail || `BloomClock request failed (${response.status} ${response.statusText}).`)
  }
  return data
}

export const apiGet = (path, options) => api(path, options)
export const apiPost = (path, body) => api(path, { method: 'POST', body: JSON.stringify(body) })
