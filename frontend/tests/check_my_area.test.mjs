import assert from 'node:assert/strict'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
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
  documentElement: { style: {} },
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
  const { executeAreaCheck } = await vite.ssrLoadModule('/src/hooks/useCheckMyArea.js')
  const { CheckAreaPage } = await vite.ssrLoadModule('/src/pages/CheckAreaPage.jsx')
  const { HomePage } = await vite.ssrLoadModule('/src/pages/HomePage.jsx')

  const locCtx = {
    location: {
      id: 'indiranagar',
      name: 'Indiranagar',
      district: 'Bengaluru Urban',
      lat: 12.9716,
      lng: 77.5946,
      source: 'preset',
    },
    locations: [
      {
        id: 'indiranagar',
        name: 'Indiranagar',
        district: 'Bengaluru Urban',
        lat: 12.9716,
        lng: 77.5946,
      },
    ],
    selectLocation: () => {},
    setManualCoordinates: () => true,
    requestGeolocation: async () => ({ ok: false, denied: true, message: 'Location access refused.' }),
    geoStatus: 'idle',
    geoError: null,
  }

  // 1. Home page stays clean (no inline results cards) and includes primary button + helper text
  const homeHtml = renderToStaticMarkup(
    React.createElement(
      MemoryRouter,
      { initialEntries: ['/'] },
      React.createElement(
        LocationContext.Provider,
        { value: locCtx },
        React.createElement(HomePage)
      )
    )
  )
  assert.ok(homeHtml.includes('Check my area now'))
  assert.ok(homeHtml.includes('Takes a few seconds. Uses your location if you allow it.'))
  assert.ok(!homeHtml.includes('Your area today'))
  assert.ok(!homeHtml.includes('Where this came from'))
  console.log('PASS Home page renders Check my area now button cleanly without inline results')

  // 2. executeAreaCheck triggers all four calls with real payloads
  const called = []
  const sampleMonitoring = {
    latitude: 12.9716,
    longitude: 77.5946,
    h3_index: '876189249ffffff',
    retrieved_at: '2026-12-06T00:00:00Z',
    weather: {
      temperature: {
        value: 26.4,
        unit: '°C',
        status: 'available',
        measurement_type: 'MODELLED',
        source: 'open-meteo',
        timestamp: '2026-12-06T00:00:00Z',
      },
      apparent_temperature: {
        value: 27.1,
        unit: '°C',
        status: 'available',
        measurement_type: 'MODELLED',
        source: 'open-meteo',
        timestamp: '2026-12-06T00:00:00Z',
      },
      relative_humidity: {
        value: 62,
        unit: '%',
        status: 'available',
        measurement_type: 'MODELLED',
        source: 'open-meteo',
        timestamp: '2026-12-06T00:00:00Z',
      },
      uv_index: {
        value: 3.2,
        unit: 'dimensionless',
        status: 'available',
        measurement_type: 'MODELLED',
        source: 'open-meteo',
        timestamp: '2026-12-06T00:00:00Z',
      },
      rainfall: {
        value: 0.0,
        unit: 'mm',
        status: 'available',
        measurement_type: 'MODELLED',
        source: 'open-meteo',
        timestamp: '2026-12-06T00:00:00Z',
      },
      wind_speed: {
        value: 8.5,
        unit: 'km/h',
        status: 'available',
        measurement_type: 'MODELLED',
        source: 'open-meteo',
        timestamp: '2026-12-06T00:00:00Z',
      },
    },
    air_quality: {
      'pm2.5': {
        value: 21.5,
        unit: 'µg/m³',
        status: 'available',
        measurement_type: 'MEASURED',
        source: 'openaq',
        timestamp: '2026-12-06T00:00:00Z',
      },
    },
    risk: {
      air_pollution_risk: { overall_score: 35.8 },
      heat_stress_risk: { overall_score: 0 },
      compound_stress: {
        valid: true,
        csi: 17.9,
        category: 'Low',
      },
    },
  }

  const allOkResults = await executeAreaCheck({
    latitude: 12.9716,
    longitude: 77.5946,
    services: {
      fetchMonitoring: async (lat, lng) => {
        called.push(`monitoring:${lat},${lng}`)
        return sampleMonitoring
      },
      fetchCsi: async () => {
        called.push('csi')
        return { '876189249ffffff': { csi: 17.9, category: 'Low' } }
      },
      evaluateRecommendations: async (payload) => {
        called.push(`recommendations:${payload.csi_score}`)
        return {
          recommendations: [
            {
              rule_id: 'R_LOW_STRESS_NORMAL',
              rule_name: 'Normal conditions check',
              action: 'Outdoor routines look fine today.',
            },
          ],
        }
      },
      explainRisk: async () => {
        called.push('explain')
        return {
          ai_available: true,
          explanation: 'Air and temperatures look steady and comfortable in your neighbourhood.',
        }
      },
    },
  })

  assert.equal(called.length, 4)
  assert.ok(called.some((c) => c.startsWith('monitoring:')))
  assert.ok(called.includes('csi'))
  assert.ok(called.includes('recommendations:17.9'))
  assert.ok(called.includes('explain'))
  console.log('PASS executeAreaCheck invokes all four backend calls cleanly')

  function renderCheckPage(url, extraProps = {}) {
    return renderToStaticMarkup(
      React.createElement(
        MemoryRouter,
        { initialEntries: [url] },
        React.createElement(
          LocationContext.Provider,
          { value: locCtx },
          React.createElement(
            Routes,
            null,
            React.createElement(Route, {
              path: '/check',
              element: React.createElement(CheckAreaPage, extraProps),
            })
          )
        )
      )
    )
  }

  // 3. /check page renders all 8 sections in strict order with plain-language labels & page tokens
  const resultsHtml = renderCheckPage('/check?lat=12.9716&lon=77.5946', {
    initialResults: allOkResults,
  })

  const orderedSections = [
    'Back to home',
    'Where you are',
    'Your area today',
    'What you should do',
    'The air and heat',
    'Quick explanation',
    'Where this came from',
    'This is general information, not medical advice.',
  ]
  let prevIndex = -1
  for (const label of orderedSections) {
    const idx = resultsHtml.indexOf(label)
    assert.ok(idx > prevIndex, `Expected "${label}" after previous section on /check`)
    prevIndex = idx
  }
  assert.ok(resultsHtml.includes('Conditions look comfortable'))
  assert.ok(resultsHtml.includes('Prototype index. Not a medical score.'))
  assert.ok(resultsHtml.includes('Sun strength'))
  assert.ok(resultsHtml.includes('Fine dust · PM2.5'))
  assert.ok(resultsHtml.includes('Rain'))
  assert.ok(resultsHtml.includes('Wind'))
  assert.ok(resultsHtml.includes('Measured'))
  assert.ok(resultsHtml.includes('Model estimate'))
  assert.ok(resultsHtml.includes('Generated from EcoPulse data. Not medical advice.'))
  assert.ok(resultsHtml.includes('Normal conditions check'))
  assert.ok(resultsHtml.includes('Change location'))
  assert.ok(resultsHtml.includes('bg-surface'))
  assert.ok(!resultsHtml.includes('results-panel-inverted'))
  console.log('PASS /check renders all 8 sections in strict order using active page theme tokens')

  // 4. Missing values render "Not available" (never "0") and null CSI explains unavailability
  const missingMonitoring = {
    ...sampleMonitoring,
    weather: {
      temperature: { value: null, unit: '°C', status: 'unavailable', measurement_type: 'UNKNOWN' },
      apparent_temperature: { value: null, unit: '°C', status: 'unavailable', measurement_type: 'UNKNOWN' },
      relative_humidity: { value: null, unit: '%', status: 'unavailable', measurement_type: 'UNKNOWN' },
      uv_index: { value: null, unit: 'dimensionless', status: 'unavailable', measurement_type: 'UNKNOWN' },
      rainfall: { value: null, unit: 'mm', status: 'unavailable', measurement_type: 'UNKNOWN' },
      wind_speed: { value: null, unit: 'km/h', status: 'unavailable', measurement_type: 'UNKNOWN' },
    },
    air_quality: {
      'pm2.5': { value: null, unit: 'µg/m³', status: 'unavailable', measurement_type: 'UNKNOWN' },
    },
    risk: {
      compound_stress: {
        valid: false,
        csi: null,
        missing_components: ['air_pollution_risk'],
      },
    },
  }

  const missingHtml = renderCheckPage('/check?lat=12.9716&lon=77.5946', {
    initialResults: {
      monitoring: { status: 'ok', data: missingMonitoring, error: null },
      csi: { status: 'ok', data: {}, error: null },
      recommendations: { status: 'ok', data: { recommendations: [] }, error: null },
      explanation: { status: 'ok', data: { ai_available: false }, error: null },
    },
  })
  assert.ok(missingHtml.includes('Not available'))
  assert.ok(missingHtml.includes('We cannot give an overall score right now'))
  assert.ok(missingHtml.includes('Explanation unavailable right now'))
  console.log('PASS /check missing values show Not available and null CSI shows friendly fallback')

  // 5. Partial failure: one failed endpoint does not hide the rest
  const partialFailureResults = await executeAreaCheck({
    latitude: 12.9716,
    longitude: 77.5946,
    services: {
      fetchMonitoring: async () => sampleMonitoring,
      fetchCsi: async () => {
        throw new Error('CSI endpoint timeout')
      },
      evaluateRecommendations: async () => {
        throw new Error('Rules endpoint offline')
      },
      explainRisk: async () => ({
        ai_available: true,
        explanation: 'Conditions remain calm today.',
      }),
    },
  })

  const partialHtml = renderCheckPage('/check?lat=12.9716&lon=77.5946', {
    initialResults: partialFailureResults,
  })
  assert.ok(partialHtml.includes('Recommendations is unavailable right now.'))
  assert.ok(partialHtml.includes('Conditions remain calm today.'))
  assert.ok(partialHtml.includes('Conditions look comfortable'))
  assert.ok(partialHtml.includes('26.4'))
  console.log('PASS /check partial failure keeps remaining sections visible alongside Try again')

  // 6. Total backend failure shows friendly unreachable notice with Try again button
  const backendDownHtml = renderCheckPage('/check?lat=12.9716&lon=77.5946', {
    initialResults: {
      monitoring: { status: 'error', data: null, error: 'Network Error' },
      csi: { status: 'error', data: null, error: 'Network Error' },
      recommendations: { status: 'error', data: null, error: 'Network Error' },
      explanation: { status: 'error', data: null, error: 'Network Error' },
    },
  })
  assert.ok(backendDownHtml.includes('We could not reach EcoPulse right now. Try again in a moment.'))
  assert.ok(backendDownHtml.includes('Try again'))
  console.log('PASS /check shows friendly unreachable message when backend is down')

  // 7. Denied location (/check?denied=1) renders single-sentence notice + manual location entry
  const deniedHtml = renderCheckPage('/check?denied=1')
  assert.ok(deniedHtml.includes('Location permission was refused. Type your city or pick a point on the map.'))
  assert.ok(deniedHtml.includes('area-city-search'))
  assert.ok(deniedHtml.includes('Pick a point on the map'))
  console.log('PASS /check denied location renders plain explanation and manual entry controls')
} finally {
  await vite.close()
}
