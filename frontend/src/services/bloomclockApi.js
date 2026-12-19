import { api, apiPost } from './api.js'

export const fetchBatches = () => api('/batches')
export const createBatch = (payload) => apiPost('/batches', payload)
export const updateBatch = (batchId, payload) =>
  api(`/batches/${batchId}`, { method: 'PUT', body: JSON.stringify(payload) })
export const fetchBatchObservations = (batchId) => api(`/batches/${batchId}/observations`)
export const createBatchObservation = (batchId, payload) => apiPost(`/batches/${batchId}/observations`, payload)
export const fetchBatchOutcomes = (batchId) => api(`/batches/${batchId}/outcomes`)

export const fetchEvents = () => api('/events')
export const createEvent = (payload) => apiPost('/events', payload)
export const fetchEventRecommendations = (eventId) => api(`/events/${eventId}/recommendations`)
export const recordEventOutcome = (eventId, payload) => apiPost(`/events/${eventId}/outcomes`, payload)

export const fetchMemoryStatus = () => api('/memory/status')
export const fetchMemoryActivity = () => api('/memory/activity')
export const recallMemories = (flowerName) => api(`/memory/recall?flower_name=${encodeURIComponent(flowerName)}`)
export const reflectOnMemories = (payload) => apiPost('/memory/reflect', payload)
