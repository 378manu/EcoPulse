import { useState, useEffect, useCallback, useRef, useMemo } from 'react'
import { useLocationContext } from '@/hooks/locationContext'
import { MonitoringContext } from '@/hooks/monitoringContext'
import {
  fetchMonitoringWithStoredFallback,
  fetchSnapshotMonitoring,
} from '@/lib/monitoringService'

const STALE_THRESHOLD_MS = 2 * 60 * 60 * 1000 // 2 hours

function computeIsStale(monitoring) {
  if (!monitoring) return false
  const timestamps = [
    ...Object.values(monitoring.weather || {}),
    ...Object.values(monitoring.air_quality || {}),
  ]
    .filter((m) => m && m.status === 'available' && m.timestamp)
    .map((m) => new Date(m.timestamp).getTime())
    .filter((t) => Number.isFinite(t))

  if (timestamps.length === 0) return false
  const newest = Math.max(...timestamps)
  return Date.now() - newest > STALE_THRESHOLD_MS
}

export function MonitoringProvider({ children }) {
  const { location, requestGeolocation, dataSourceMode } = useLocationContext()
  const [fetchState, setFetchState] = useState({
    key: null,
    monitoring: null,
    error: null,
  })
  const [refreshTick, setRefreshTick] = useState(0)
  const requestedGeoOnce = useRef(false)

  const activeKey = `${dataSourceMode}:${location.name}:${location.lat},${location.lng}#${refreshTick}`
  const loading = fetchState.key !== activeKey
  const monitoring = fetchState.key === activeKey ? fetchState.monitoring : null
  const error = fetchState.key === activeKey ? fetchState.error : null

  useEffect(() => {
    if (!requestedGeoOnce.current && dataSourceMode === 'live') {
      requestedGeoOnce.current = true
      requestGeolocation()
    }
  }, [requestGeolocation, dataSourceMode])

  useEffect(() => {
    const controller = new AbortController()
    let active = true
    const req =
      dataSourceMode === 'snapshot'
        ? fetchSnapshotMonitoring({
            locationName: location.name,
            latitude: location.lat,
            longitude: location.lng,
            signal: controller.signal,
          })
        : fetchMonitoringWithStoredFallback(location.lat, location.lng, {
            signal: controller.signal,
          })

    req
      .then((result) => {
        if (active) {
          setFetchState({ key: activeKey, monitoring: result, error: null })
        }
      })
      .catch((err) => {
        if (!active || err?.name === 'CanceledError' || err?.name === 'AbortError') return
        const detail = err?.response?.data?.error || err?.response?.data?.detail || err?.message
        setFetchState({
          key: activeKey,
          monitoring: null,
          error: detail || 'Unable to load environmental monitoring data from the backend.',
        })
      })
    return () => {
      active = false
      controller.abort()
    }
  }, [activeKey, dataSourceMode, location.name, location.lat, location.lng])

  const refresh = useCallback(() => {
    setRefreshTick((t) => t + 1)
  }, [])

  const isStale = useMemo(
    () => (dataSourceMode === 'snapshot' ? false : computeIsStale(monitoring)),
    [dataSourceMode, monitoring]
  )

  const value = useMemo(
    () => ({
      monitoring,
      loading,
      error,
      isStale,
      refresh,
    }),
    [monitoring, loading, error, isStale, refresh]
  )

  return <MonitoringContext.Provider value={value}>{children}</MonitoringContext.Provider>
}
