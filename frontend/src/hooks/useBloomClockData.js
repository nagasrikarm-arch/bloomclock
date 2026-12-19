import { useCallback, useEffect, useState } from 'react'
import { fetchBatches, fetchEvents, fetchMemoryActivity, fetchMemoryStatus } from '../services/bloomclockApi.js'

export function useBloomClockData(enabled = true) {
  const [batches, setBatches] = useState([])
  const [events, setEvents] = useState([])
  const [memoryStatus, setMemoryStatus] = useState(null)
  const [memoryActivity, setMemoryActivity] = useState([])
  const [memoryActivityError, setMemoryActivityError] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [recommendations, setRecommendations] = useState({})

  const reload = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const [batchRows, eventRows] = await Promise.all([fetchBatches(), fetchEvents()])
      setBatches(batchRows)
      setEvents(eventRows)
      setRecommendations({})
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
    const [memory, activity] = await Promise.allSettled([fetchMemoryStatus(), fetchMemoryActivity()])
    if (memory.status === 'fulfilled') setMemoryStatus(memory.value)
    else setMemoryStatus({ status: 'offline', message: 'Memory offline. Local records remain available.' })
    if (activity.status === 'fulfilled') {
      setMemoryActivity(activity.value)
      setMemoryActivityError('')
    } else {
      setMemoryActivity([])
      setMemoryActivityError(
        activity.reason instanceof Error ? activity.reason.message : String(activity.reason),
      )
    }
  }, [])

  useEffect(() => {
    if (enabled) {
      reload()
    } else {
      setBatches([])
      setEvents([])
      setMemoryStatus(null)
      setMemoryActivity([])
      setMemoryActivityError('')
      setRecommendations({})
      setError('')
      setLoading(false)
    }
  }, [enabled, reload])

  return {
    batches,
    events,
    memoryStatus,
    memoryActivity,
    memoryActivityError,
    loading,
    error,
    recommendations,
    setRecommendations,
    reload,
  }
}
