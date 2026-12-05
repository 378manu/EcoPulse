/**
 * API service layer for EcoPulse Phase 4 ingestion and observation endpoints.
 *
 * Each function attempts the live backend call and falls back to clearly
 * labelled demonstration data when the API is unreachable. Fallbacks are
 * always flagged with `sample: true` so the UI can label them honestly.
 */

import { api } from './api'
import {
  DEMO_ENVIRONMENT,
  DEMO_LOCATIONS,
  DEMO_POLLUTANTS,
} from './demoData'

const API_PREFIX = '/api/v1'

/**
 * List environmental observations, optionally filtered.
 * @returns {Promise<{ok: boolean, observations: Array, sample?: boolean}>}
 */
export async function fetchObservations({ parameterName, minValue, maxValue, signal } = {}) {
  try {
    const params = {}
    if (parameterName) params.parameter_name = parameterName
    if (minValue !== undefined) params.min_value = minValue
    if (maxValue !== undefined) params.max_value = maxValue
    const { data } = await api.get(`${API_PREFIX}/observations`, { params, signal })
    return { ok: true, observations: data?.data?.observations ?? [] }
  } catch (error) {
    if (error?.name === 'AbortError') throw error
    // Fall back to demonstration observations built from demo data.
    const fallback = DEMO_LOCATIONS.map((loc) => ({
      id: `demo-${loc.id}`,
      parameter_name: 'aqi',
      measured_value: loc.aqi,
      unit: 'AQI',
      observation_ts: DEMO_ENVIRONMENT.updatedAt,
      latitude: loc.lat,
      longitude: loc.lng,
      quality_status: 'raw',
      location_id: loc.id,
    }))
    return { ok: true, observations: fallback, sample: true }
  }
}

/**
 * Create a single environmental observation.
 * @returns {Promise<{ok: boolean, observation?: object, sample?: boolean}>}
 */
export async function createObservation(payload) {
  try {
    const { data } = await api.post(`${API_PREFIX}/observations`, null, {
      params: payload,
    })
    return { ok: true, observation: data?.data ?? null }
  } catch (error) {
    return { ok: false, error: error?.message ?? 'Failed to create observation', sample: true }
  }
}

/**
 * Trigger an Open-Meteo ingestion run for the given coordinates.
 * @returns {Promise<{ok: boolean, summary?: object, sample?: boolean}>}
 */
export async function triggerOpenMeteoIngestion(latitude, longitude) {
  try {
    const { data } = await api.post(`${API_PREFIX}/ingestion/open-meteo`, null, {
      params: { latitude, longitude },
    })
    return { ok: true, summary: data?.data ?? null }
  } catch (error) {
    return {
      ok: false,
      error: error?.message ?? 'Open-Meteo ingestion failed',
      sample: true,
    }
  }
}

/**
 * Trigger an OpenAQ ingestion run for the given coordinates.
 * @returns {Promise<{ok: boolean, summary?: object, sample?: boolean}>}
 */
export async function triggerOpenAQIngestion(latitude, longitude) {
  try {
    const { data } = await api.post(`${API_PREFIX}/ingestion/open-aq`, null, {
      params: { latitude, longitude },
    })
    return { ok: true, summary: data?.data ?? null }
  } catch (error) {
    return {
      ok: false,
      error: error?.message ?? 'OpenAQ ingestion failed',
      sample: true,
    }
  }
}

/**
 * Trigger an Overpass geographic-context ingestion run for the given coordinates.
 * @returns {Promise<{ok: boolean, summary?: object, sample?: boolean}>}
 */
export async function triggerOverpassIngestion(latitude, longitude) {
  try {
    const { data } = await api.post(`${API_PREFIX}/ingestion/overpass`, null, {
      params: { latitude, longitude },
    })
    return { ok: true, summary: data?.data ?? null }
  } catch (error) {
    return {
      ok: false,
      error: error?.message ?? 'Overpass ingestion failed',
      sample: true,
    }
  }
}

/**
 * Derive pollutant breakdown from observations, falling back to demo data.
 */
export function pollutantsFromObservations(observations, fallback = DEMO_POLLUTANTS) {
  if (!observations || observations.length === 0) return fallback
  const byName = new Map()
  for (const obs of observations) {
    if (!obs?.parameter_name) continue
    byName.set(obs.parameter_name, obs)
  }
  const result = []
  for (const [name, obs] of byName) {
    result.push({
      name,
      value: obs.measured_value,
      unit: obs.unit,
      limit: null,
      status: 'observed',
    })
  }
  return result.length > 0 ? result : fallback
}
