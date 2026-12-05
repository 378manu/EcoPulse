/**
 * Location Monitoring (Feature 1) and Recommendation Engine (Feature 7) API service.
 * Uses the shared Axios `api` instance. Never fabricates live data on error.
 */

import { api } from './api'

const API_PREFIX = '/api/v1'

/**
 * Fetch current weather & model-based air quality from Open-Meteo via backend,
 * persist observations in PostgreSQL, and receive backend CSI + recommendations.
 */
export async function fetchLocationMonitoring(latitude, longitude, { signal } = {}) {
  const { data } = await api.post(
    `${API_PREFIX}/monitoring/location`,
    { latitude: Number(latitude), longitude: Number(longitude) },
    { signal, timeout: 25000 }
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
 * Evaluate deterministic recommendation rules directly on the backend.
 */
export async function evaluateRecommendations(payload, { signal } = {}) {
  const { data } = await api.post(`${API_PREFIX}/recommendations/evaluate`, payload, { signal })
  return data?.data ?? null
}
