/**
 * Phase 5 map service: fetches H3 hexagonal environmental risk data from the
 * backend and provides utilities for rendering hexagons on Leaflet.
 *
 * Data is fetched from /api/v1/geospatial/cells which returns GeoJSON
 * polygons with per-cell air pollution, heat stress and compound stress
 * risk scores.  When the API is unreachable the caller falls back to demo
 * data (clearly labelled).
 */

import { api } from './api'

const API_PREFIX = '/api/v1'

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
  if (score == null || score === undefined) return '#9ca3af' // gray for missing
  if (score <= 20) return '#34d399'
  if (score <= 40) return '#fbbf24'
  if (score <= 60) return '#f97316'
  if (score <= 80) return '#ef4444'
  return '#dc2626'
}

export function scoreColorByRisk(category) {
  const map = { low: '#34d399', moderate: '#fbbf24', elevated: '#f97316', high: '#ef4444', 'very high': '#dc2626' }
  return map[category] ?? '#9ca3af'
}

function getNestedValue(obj, path) {
  if (!path || !obj) return null
  return path.split('.').reduce((o, k) => (o ? o[k] : undefined), obj)
}

/**
 * Fetch cells from the backend API.
 * @returns {Promise<{ok: boolean, cells: Array, sample?: boolean}>}
 */
export async function fetchRiskCells({ limit = 200, offset = 0 } = {}) {
  try {
    const { data } = await api.get(`${API_PREFIX}/geospatial/cells`, {
      params: { limit, offset },
    })
    return { ok: true, cells: data?.data?.cells ?? [] }
  } catch {
    return { ok: true, cells: [], sample: true }
  }
}

/**
 * Fetch hotspot list from the backend API.
 */
export async function fetchHotspots() {
  try {
    const { data } = await api.get(`${API_PREFIX}/environmental-risk/hotspots`)
    return { ok: true, hotspots: data?.data?.hotspots ?? [], counts: data?.data?.counts ?? {}, excluded: data?.data?.excluded ?? [] }
  } catch {
    return { ok: true, hotspots: [], counts: {}, excluded: [], sample: true }
  }
}

export { getNestedValue, api }