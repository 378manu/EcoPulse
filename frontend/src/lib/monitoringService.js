/**
 * Location Monitoring (Feature 1) and Recommendation Engine (Feature 7) API service.
 * Uses the shared Axios `api` instance. Never fabricates live data on error.
 */

import { api } from '@/api/client'

const API_PREFIX = '/api/v1'

/**
 * Fetch current weather & model-based air quality from Open-Meteo via backend,
 * persist observations in PostgreSQL, and receive backend CSI + recommendations.
 */
export async function fetchLocationMonitoring(latitude, longitude, { signal, timeout = 6000 } = {}) {
  const { data } = await api.post(
    `${API_PREFIX}/monitoring/location`,
    { latitude: Number(latitude), longitude: Number(longitude) },
    { signal, timeout }
  )
  return data?.data ?? null
}

/**
 * Fetch latest stored observations near coordinates via PostGIS spatial query.
 */
export async function fetchLatestStoredMonitoring(latitude, longitude, { radiusKm = 10, signal } = {}) {
  const { data } = await api.get(`${API_PREFIX}/monitoring/latest`, {
    params: { latitude: Number(latitude), longitude: Number(longitude), radius_km: radiusKm },
    signal,
  })
  return data?.data ?? null
}

/**
 * Fetch stored Delhi snapshot observations (`GET /api/v1/monitoring/snapshot`).
 * Never triggers live provider fetching; returns unavailable fields when missing.
 */
export async function fetchSnapshotMonitoring(
  { locationName, latitude, longitude, signal } = {}
) {
  const params = {}
  if (locationName) params.location_name = locationName
  if (latitude != null && longitude != null) {
    params.latitude = Number(latitude)
    params.longitude = Number(longitude)
  }
  const { data } = await api.get(`${API_PREFIX}/monitoring/snapshot`, {
    params,
    signal,
  })
  return data?.data ?? null
}

/**
 * Fetch live monitoring and automatically fall back to latest stored backend
 * observations (GET /api/v1/monitoring/latest) if live ingestion times out or
 * upstream Open-Meteo is rate-limited.
 */
export async function fetchMonitoringWithStoredFallback(
  latitude,
  longitude,
  { radiusKm = 50, signal } = {}
) {
  try {
    const live = await fetchLocationMonitoring(latitude, longitude, { signal, timeout: 6000 })
    if (live) return live
  } catch (err) {
    if (err?.name === 'CanceledError' || err?.name === 'AbortError' || signal?.aborted) {
      throw err
    }
  }
  return await fetchLatestStoredMonitoring(latitude, longitude, { radiusKm, signal })
}

/**
 * Evaluate deterministic recommendation rules directly on the backend.
 */
export async function evaluateRecommendations(payload, { signal } = {}) {
  const { data } = await api.post(`${API_PREFIX}/recommendations`, payload, { signal })
  return data?.data ?? null
}

/**
 * Evaluate context-aware guidance (Feature 6) with optional profile_id.
 */
export async function evaluateGuidance(payload, { signal } = {}) {
  const { data } = await api.post(`${API_PREFIX}/guidance`, payload, { signal })
  return data?.data ?? null
}

/**
 * Evaluate personal recommendations (`POST /api/v1/recommendations/personal`).
 */
export async function evaluatePersonalRecommendations(payload, { signal } = {}) {
  const { data } = await api.post(`${API_PREFIX}/recommendations/personal`, payload, { signal })
  return data?.data ?? null
}

/**
 * Request a validated plain-language AI explanation from the backend.
 * Always returns structured_data even if LLM is unavailable.
 */
export async function explainEnvironmentalRisk(monitoring, { signal } = {}) {
  if (!monitoring) return null

  const sources = Array.from(
    new Set(
      [
        ...Object.values(monitoring.weather || {}),
        ...Object.values(monitoring.air_quality || {}),
      ]
        .filter((m) => m && m.status === 'available' && m.source)
        .map((m) => `${m.source} (${m.measurement_type})`)
    )
  )

  const hasUnavailable = [
    ...Object.values(monitoring.weather || {}),
    ...Object.values(monitoring.air_quality || {}),
  ].some((m) => m && m.status !== 'available')

  const payload = {
    latitude: monitoring.latitude,
    longitude: monitoring.longitude,
    h3_index: monitoring.h3_index,
    weather: monitoring.weather || {},
    air_quality: monitoring.air_quality || {},
    air_pollution_risk: monitoring.risk?.air_pollution_risk || null,
    heat_stress_risk: monitoring.risk?.heat_stress_risk || null,
    compound_stress: monitoring.risk?.compound_stress || null,
    data_status: hasUnavailable ? 'partial' : 'available',
    sources,
    timestamp: monitoring.retrieved_at || null,
  }

  const { data } = await api.post(`${API_PREFIX}/environmental-risk/explain`, payload, {
    signal,
    timeout: 25000,
  })
  return data?.data ?? null
}
