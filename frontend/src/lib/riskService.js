/**
 * H3 Geospatial Risk Map service (Feature 3).
 * Fetches H3 hexagonal GeoJSON features and risk cells from the backend API.
 * Uses the shared Axios `api` instance. Never fabricates H3 cells or scores.
 */

import { api } from '@/api/client'

const API_PREFIX = '/api/v1'

const INSUFFICIENT_LEGEND_ITEM = { label: 'Insufficient data', color: '#64748b' }

export const RISK_METRICS = {
  air_pollution: {
    key: 'air_pollution',
    label: 'Air Pollution Risk',
    colorField: 'air_pollution_risk.overall_score',
    legend: [
      { label: 'Low (0-20)', color: '#34d399' },
      { label: 'Moderate (20-40)', color: '#fbbf24' },
      { label: 'Elevated (40-60)', color: '#f97316' },
      { label: 'High (60-80)', color: '#ef4444' },
      { label: 'Very High (80-100)', color: '#dc2626' },
      INSUFFICIENT_LEGEND_ITEM,
    ],
  },
  heat_stress: {
    key: 'heat_stress',
    label: 'Heat Stress Risk',
    colorField: 'heat_stress_risk.overall_score',
    legend: [
      { label: 'Low (0-20)', color: '#34d399' },
      { label: 'Moderate (20-40)', color: '#fbbf24' },
      { label: 'Elevated (40-60)', color: '#f97316' },
      { label: 'High (60-80)', color: '#ef4444' },
      { label: 'Very High (80-100)', color: '#dc2626' },
      INSUFFICIENT_LEGEND_ITEM,
    ],
  },
  compound_stress: {
    key: 'compound_stress',
    label: 'Compound Stress (CSI)',
    colorField: 'compound_stress.csi',
    legend: [
      { label: 'Low (0-20)', color: '#34d399' },
      { label: 'Moderate (20-40)', color: '#fbbf24' },
      { label: 'Elevated (40-60)', color: '#f97316' },
      { label: 'High (60-80)', color: '#ef4444' },
      { label: 'Very High (80-100)', color: '#dc2626' },
      INSUFFICIENT_LEGEND_ITEM,
    ],
  },
  none: {
    key: 'none',
    label: 'None',
    colorField: null,
    legend: [],
  },
}

export function scoreColor(score) {
  if (score == null || score === undefined) return '#64748b' // slate gray for insufficient/missing
  if (score <= 20) return '#34d399'
  if (score <= 40) return '#fbbf24'
  if (score <= 60) return '#f97316'
  if (score <= 80) return '#ef4444'
  return '#dc2626'
}

export function scoreColorByRisk(category) {
  const map = {
    low: '#34d399',
    moderate: '#fbbf24',
    elevated: '#f97316',
    high: '#ef4444',
    'very high': '#dc2626',
  }
  return map[String(category || '').toLowerCase()] ?? '#64748b'
}

function getNestedValue(obj, path) {
  if (!path || !obj) return null
  return path.split('.').reduce((o, k) => (o ? o[k] : undefined), obj)
}

/**
 * Fetch H3 cells as a GeoJSON FeatureCollection from the backend API.
 */
export async function fetchGeoJsonCells({
  latitude,
  longitude,
  kRing = 1,
  hoursBack = 24,
  limit = 200,
  signal,
} = {}) {
  const params = { limit, hours_back: hoursBack }
  if (latitude != null && longitude != null) {
    params.latitude = Number(latitude)
    params.longitude = Number(longitude)
    params.k_ring = kRing
  }
  const { data } = await api.get(`${API_PREFIX}/geospatial/cells/geojson`, {
    params,
    signal,
  })
  return {
    ok: true,
    featureCollection: data,
    features: data?.features ?? [],
    metadata: data?.metadata ?? {},
  }
}

/**
 * Fetch cells from the backend API (paginated JSON list).
 */
export async function fetchRiskCells({ limit = 200, offset = 0, latitude, longitude, kRing = 1 } = {}) {
  try {
    const params = { limit, offset }
    if (latitude != null && longitude != null) {
      params.latitude = Number(latitude)
      params.longitude = Number(longitude)
      params.k_ring = kRing
    }
    const { data } = await api.get(`${API_PREFIX}/geospatial/cells`, { params })
    return { ok: true, cells: data?.data?.cells ?? [] }
  } catch (error) {
    return { ok: false, cells: [], error: error?.message || 'Failed to load H3 cells' }
  }
}

/**
 * Fetch hotspot list from the backend API.
 */
export async function fetchHotspots() {
  try {
    const { data } = await api.get(`${API_PREFIX}/environmental-risk/hotspots`)
    return {
      ok: true,
      hotspots: data?.data?.hotspots ?? [],
      counts: data?.data?.counts ?? {},
      excluded: data?.data?.excluded ?? [],
    }
  } catch (error) {
    return {
      ok: false,
      hotspots: [],
      counts: {},
      excluded: [],
      error: error?.message || 'Failed to load hotspots',
    }
  }
}

export { getNestedValue, api }
