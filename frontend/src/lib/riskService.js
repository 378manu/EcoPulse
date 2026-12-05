/**
 * H3 Geospatial Risk Map service (Feature 3).
 * Fetches H3 hexagonal GeoJSON features and risk cells from the backend API.
 * Uses approved muted botanical risk tokens and always pairs colours with text labels.
 */

import { api } from '@/api/client'

const API_PREFIX = '/api/v1'

const FALLBACK_TOKENS = {
  low: '#DDEB9D',
  moderate: '#EEDB95',
  elevated: '#EBC899',
  high: '#C26D54',
  veryHigh: '#9C4E3B',
  insufficient: '#E6E1D3',
  insufficientStroke: '#5F7546',
  textPrimary: '#405B38',
  textSecondary: '#5F7546',
}

export function getRiskTokenColor(cssVarName, fallbackHex) {
  if (typeof window === 'undefined' || typeof document === 'undefined') {
    return fallbackHex
  }
  try {
    const val = window.getComputedStyle(document.documentElement).getPropertyValue(cssVarName).trim()
    return val || fallbackHex
  } catch {
    return fallbackHex
  }
}

export function getPaletteTokens() {
  return {
    low: getRiskTokenColor('--risk-low', FALLBACK_TOKENS.low),
    moderate: getRiskTokenColor('--risk-moderate', FALLBACK_TOKENS.moderate),
    elevated: getRiskTokenColor('--risk-high', FALLBACK_TOKENS.elevated),
    high: getRiskTokenColor('--risk-very-high-alt', FALLBACK_TOKENS.high),
    veryHigh: getRiskTokenColor('--risk-very-high', FALLBACK_TOKENS.veryHigh),
    insufficient: getRiskTokenColor('--risk-insufficient', FALLBACK_TOKENS.insufficient),
    insufficientStroke: getRiskTokenColor('--risk-insufficient-stroke', FALLBACK_TOKENS.insufficientStroke),
    textPrimary: getRiskTokenColor('--text-primary', FALLBACK_TOKENS.textPrimary),
    textSecondary: getRiskTokenColor('--text-secondary', FALLBACK_TOKENS.textSecondary),
  }
}

export function buildLegendItems() {
  const t = getPaletteTokens()
  return [
    { label: 'Low (0-20)', color: t.low },
    { label: 'Moderate (20-40)', color: t.moderate },
    { label: 'Elevated (40-60)', color: t.elevated },
    { label: 'High (60-80)', color: t.high },
    { label: 'Very High (80-100)', color: t.veryHigh },
    { label: 'Insufficient data', color: t.insufficient, hatched: true },
  ]
}

export const RISK_METRICS = {
  air_pollution: {
    key: 'air_pollution',
    label: 'Air Pollution Risk',
    colorField: 'air_pollution_risk.overall_score',
    get legend() {
      return buildLegendItems()
    },
  },
  heat_stress: {
    key: 'heat_stress',
    label: 'Heat Stress Risk',
    colorField: 'heat_stress_risk.overall_score',
    get legend() {
      return buildLegendItems()
    },
  },
  compound_stress: {
    key: 'compound_stress',
    label: 'Compound Stress (CSI)',
    colorField: 'compound_stress.csi',
    get legend() {
      return buildLegendItems()
    },
  },
  none: {
    key: 'none',
    label: 'None',
    colorField: null,
    legend: [],
  },
}

export function scoreLabel(score) {
  if (score == null || score === undefined) return 'Insufficient data'
  if (score <= 20) return 'Low'
  if (score <= 40) return 'Moderate'
  if (score <= 60) return 'Elevated'
  if (score <= 80) return 'High'
  return 'Very High'
}

export function scoreColor(score) {
  const t = getPaletteTokens()
  if (score == null || score === undefined) return t.insufficient
  if (score <= 20) return t.low
  if (score <= 40) return t.moderate
  if (score <= 60) return t.elevated
  if (score <= 80) return t.high
  return t.veryHigh
}

export function scoreColorByRisk(category) {
  const t = getPaletteTokens()
  const map = {
    low: t.low,
    moderate: t.moderate,
    elevated: t.elevated,
    high: t.high,
    'very high': t.veryHigh,
  }
  return map[String(category || '').toLowerCase()] ?? t.insufficient
}

export function riskBadgeClasses(categoryOrScore) {
  const key =
    typeof categoryOrScore === 'number'
      ? scoreLabel(categoryOrScore).toLowerCase()
      : String(categoryOrScore || '').toLowerCase()

  switch (key) {
    case 'low':
      return 'bg-risk-low text-risk-low-text border-border-subtle'
    case 'moderate':
      return 'bg-risk-moderate text-risk-moderate-text border-border-muted'
    case 'elevated':
      return 'bg-risk-high text-risk-high-text border-border-muted'
    case 'high':
    case 'very high':
      return 'bg-risk-very-high text-risk-very-high-text border-risk-very-high'
    default:
      return 'risk-hatched border-risk-insufficient-stroke text-risk-insufficient-text'
  }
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
  snapshot = false,
  limit = 200,
  signal,
} = {}) {
  const params = { limit }
  if (snapshot) {
    params.snapshot = true
  } else {
    params.hours_back = hoursBack
  }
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
 * Fetch per-cell Compound Stress Index (CSI) summary from the backend API.
 */
export async function fetchCompoundStress({ resolution, hoursBack = 24, signal } = {}) {
  const params = { hours_back: hoursBack }
  if (resolution != null) params.resolution = resolution
  const { data } = await api.get(`${API_PREFIX}/environmental-risk/compound-stress`, {
    params,
    signal,
  })
  return data?.data ?? null
}

/**
 * Fetch hotspot list from the backend API.
 */
export async function fetchHotspots({ snapshot = false } = {}) {
  try {
    const params = snapshot ? { snapshot: true } : {}
    const { data } = await api.get(`${API_PREFIX}/environmental-risk/hotspots`, { params })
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
