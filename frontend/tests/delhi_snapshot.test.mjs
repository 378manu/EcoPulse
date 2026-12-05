import assert from 'node:assert/strict'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router-dom'
import { createServer } from 'vite'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const frontendRoot = path.resolve(__dirname, '..')

const store = new Map()
globalThis.window = {
  location: { href: 'http://localhost/' },
  addEventListener() {},
  removeEventListener() {},
  matchMedia: () => ({
    matches: false,
    addEventListener() {},
    removeEventListener() {},
  }),
  localStorage: {
    getItem: (k) => (store.has(k) ? store.get(k) : null),
    setItem: (k, v) => store.set(k, String(v)),
    removeItem: (k) => store.delete(k),
    clear: () => store.clear(),
  },
  devicePixelRatio: 1,
}
globalThis.document = {
  createElement: () => ({
    style: {},
    classList: { add() {}, remove() {}, contains: () => false },
    setAttribute() {},
    appendChild() {},
    addEventListener() {},
    removeEventListener() {},
    getBoundingClientRect: () => ({ top: 0, left: 0, width: 0, height: 0 }),
  }),
  documentElement: { style: {}, classList: { add() {}, remove() {}, contains: () => false } },
  body: {},
  addEventListener() {},
  removeEventListener() {},
}
if (typeof globalThis.navigator === 'undefined') {
  globalThis.navigator = { userAgent: 'node', platform: 'node' }
}

const vite = await createServer({
  root: frontendRoot,
  server: { middlewareMode: true },
  appType: 'custom',
  logLevel: 'silent',
})

try {
  const { LocationContext } = await vite.ssrLoadModule('/src/hooks/locationContext.js')
  const { MonitoringContext } = await vite.ssrLoadModule('/src/hooks/monitoringContext.js')
  const { ProfileContext } = await vite.ssrLoadModule('/src/hooks/profileContext.js')
  const { DELHI_SNAPSHOT_LOCATIONS } = await vite.ssrLoadModule('/src/lib/delhiLocations.js')
  const { PRESET_LOCATIONS } = await vite.ssrLoadModule('/src/lib/presetLocations.js')
  const { MonitoringPage } = await vite.ssrLoadModule('/src/pages/MonitoringPage.jsx')
  const { CSIPage } = await vite.ssrLoadModule('/src/pages/CSIPage.jsx')
  const { RecommendationsPage } = await vite.ssrLoadModule('/src/pages/RecommendationsPage.jsx')
  const { ExplanationPage } = await vite.ssrLoadModule('/src/pages/ExplanationPage.jsx')
  const { RiskMapPage } = await vite.ssrLoadModule('/src/pages/RiskMapPage.jsx')

  const collectedAt = '2026-12-06T02:40:00Z'

  const snapshotMonitoringOk = {
    latitude: 28.6327,
    longitude: 77.2197,
    h3_index: '873da1091ffffff',
    data_source_mode: 'snapshot',
    location_name: 'Connaught Place',
    has_snapshot: true,
    snapshot_collected_at: collectedAt,
    retrieved_at: collectedAt,
    weather: {
      temperature: {
        parameter: 'temperature',
        value: 22.4,
        unit: '°C',
        source: 'open-meteo',
        source_label: 'Open-Meteo Weather (NWP model)',
        timestamp: collectedAt,
        measurement_type: 'MODELLED',
        status: 'available',
      },
      uv_index: {
        parameter: 'uv_index',
        value: null,
        unit: 'dimensionless',
        source: 'open-meteo',
        measurement_type: 'UNKNOWN',
        status: 'unavailable',
      },
    },
    air_quality: {
      'pm2.5': {
        parameter: 'pm2.5',
        value: 148.0,
        unit: 'µg/m³',
        source: 'open-meteo-air-quality',
        source_label: 'Open-Meteo Air Quality (CAMS model-based, not official sensor)',
        timestamp: collectedAt,
        measurement_type: 'MODELLED',
        status: 'available',
      },
    },
    risk: {
      air_pollution_risk: { overall_score: 72.0, highest_contributor: 'pm2.5', per_parameter: {} },
      heat_stress_risk: { overall_score: 20.0, valid_param_count: 3, per_parameter: {} },
      compound_stress: {
        csi: 46.0,
        air_component: 72.0,
        heat_component: 20.0,
        category: 'Elevated',
        methodology_version: 'csi-prototype-v1',
        valid: true,
      },
    },
    recommendations: { config_version: 'v1', recommendations: [], rules_triggered: [], missing_parameters: [] },
    provider_errors: {},
  }

  const snapshotMonitoringEmpty = {
    latitude: 28.85,
    longitude: 77.1,
    h3_index: '873da1000ffffff',
    data_source_mode: 'snapshot',
    location_name: 'Narela',
    has_snapshot: false,
    snapshot_collected_at: null,
    snapshot_message: 'No snapshot for this location',
    retrieved_at: collectedAt,
    weather: {
      temperature: { parameter: 'temperature', value: null, unit: '°C', measurement_type: 'UNKNOWN', status: 'unavailable' },
    },
    air_quality: {
      'pm2.5': { parameter: 'pm2.5', value: null, unit: 'µg/m³', measurement_type: 'UNKNOWN', status: 'unavailable' },
    },
    risk: { air_pollution_risk: null, heat_stress_risk: null, compound_stress: null },
    recommendations: { config_version: 'v1', recommendations: [], rules_triggered: [], missing_parameters: [] },
    provider_errors: {},
  }

  function renderPage(PageComponent, monitoringValue, locationOverride = DELHI_SNAPSHOT_LOCATIONS[0]) {
    const locCtx = {
      location: locationOverride,
      locations: PRESET_LOCATIONS,
      snapshotLocations: DELHI_SNAPSHOT_LOCATIONS,
      dataSourceMode: 'snapshot',
      setDataSourceMode: () => {},
      selectLocation: () => {},
      selectSnapshotLocation: () => {},
      setManualCoordinates: () => true,
      requestGeolocation: async () => ({ ok: false }),
      geoStatus: 'idle',
      geoError: null,
      selectionVersion: 0,
    }
    const monCtx = {
      monitoring: monitoringValue,
      loading: false,
      error: null,
      isStale: false,
      refresh: () => {},
    }
    const profCtx = { profileId: null, profile: null, loading: false }

    return renderToStaticMarkup(
      React.createElement(
        MemoryRouter,
        null,
        React.createElement(
          LocationContext.Provider,
          { value: locCtx },
          React.createElement(
            MonitoringContext.Provider,
            { value: monCtx },
            React.createElement(
              ProfileContext.Provider,
              { value: profCtx },
              React.createElement(PageComponent)
            )
          )
        )
      )
    )
  }

  // 1. Check 8 Delhi locations + location picker options render
  assert.equal(DELHI_SNAPSHOT_LOCATIONS.length, 8)
  const monHtml = renderPage(MonitoringPage, snapshotMonitoringOk)
  assert.ok(monHtml.includes('Use live data'), 'LocationBar includes Use live data option')
  assert.ok(monHtml.includes('Use Delhi snapshot'), 'LocationBar includes Use Delhi snapshot option')
  assert.ok(monHtml.includes('Connaught Place') && monHtml.includes('Narela'), 'Picker lists Delhi points')
  assert.ok(monHtml.includes('Showing stored readings collected on 2026-12-06 UTC. Not live.'), 'MonitoringPage shows Not live banner')
  assert.ok(monHtml.includes('Collected 2026-12-06 02:40 UTC, Open-Meteo, model estimate.'), 'MonitoringPage shows Collected UTC badge')
  assert.ok(monHtml.includes('Not available'), 'Missing uv_index displays Not available')
  console.log('PASS MonitoringPage renders Delhi snapshot banner, Collected UTC badge, picker, and Not available')

  // 2. CSI, Recommendations, Explanation, and Risk Map show Not live banner + Collected badge
  for (const [label, Comp] of [
    ['CSIPage', CSIPage],
    ['RecommendationsPage', RecommendationsPage],
    ['ExplanationPage', ExplanationPage],
    ['RiskMapPage', RiskMapPage],
  ]) {
    const html = renderPage(Comp, snapshotMonitoringOk)
    assert.ok(html.includes('Showing stored readings collected on 2026-12-06 UTC. Not live.'), `${label} shows Not live banner`)
    assert.ok(html.includes('Collected 2026-12-06 02:40 UTC, Open-Meteo, model estimate.'), `${label} shows Collected badge`)
  }
  console.log('PASS CSI, Recommendations, Explanation, and RiskMap pages show snapshot banner and Collected UTC badge')

  // 3. Missing snapshot location renders "No snapshot for this location" and "Not available"
  for (const [label, Comp] of [
    ['MonitoringPage', MonitoringPage],
    ['CSIPage', CSIPage],
    ['RecommendationsPage', RecommendationsPage],
    ['ExplanationPage', ExplanationPage],
  ]) {
    const emptyHtml = renderPage(Comp, snapshotMonitoringEmpty, DELHI_SNAPSHOT_LOCATIONS[7])
    assert.ok(emptyHtml.includes('No snapshot for this location'), `${label} shows missing snapshot message`)
    assert.ok(emptyHtml.includes('Not available'), `${label} shows Not available instead of 0`)
  }
  console.log('PASS Missing snapshot location shows No snapshot for this location and Not available')
} finally {
  await vite.close()
}
