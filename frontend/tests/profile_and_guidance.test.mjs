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
  const { ProfileContext } = await vite.ssrLoadModule('/src/hooks/profileContext.js')
  const { MonitoringContext } = await vite.ssrLoadModule('/src/hooks/monitoringContext.js')
  const { LocationContext } = await vite.ssrLoadModule('/src/hooks/locationContext.js')
  const { default: ProfilePage } = await vite.ssrLoadModule('/src/pages/ProfilePage.jsx')
  const { default: RecommendationsPage } = await vite.ssrLoadModule('/src/pages/RecommendationsPage.jsx')
  const profileService = await vite.ssrLoadModule('/src/lib/profileService.js')
  const { api } = await vite.ssrLoadModule('/src/api/client.js')

  const baseProfileCtx = {
    profileId: null,
    profile: null,
    loading: false,
    error: null,
    refreshProfile: async () => null,
    saveProfile: async () => null,
    editProfile: async () => null,
    loadSensitiveForEdit: async () => null,
    removeProfile: async () => {},
  }

  // 1. Profile form renders with notice, all sections optional, and Skip button
  const profileHtml = renderToStaticMarkup(
    React.createElement(
      MemoryRouter,
      { initialEntries: ['/profile'] },
      React.createElement(
        ProfileContext.Provider,
        { value: baseProfileCtx },
        React.createElement(ProfilePage)
      )
    )
  )
  assert.ok(profileHtml.includes('Your profile is optional.'))
  assert.ok(profileHtml.includes('A. Basic Information (All Optional)'))
  assert.ok(profileHtml.includes('B. Outdoor Activity'))
  assert.ok(profileHtml.includes('C. Optional Health-Related Information (Sensitive)'))
  assert.ok(profileHtml.includes('Skip profile'))
  assert.ok(profileHtml.includes('Save profile'))
  // Sensitive inputs disabled when consent checkbox is false
  assert.ok(profileHtml.includes('disabled=""'))
  console.log('PASS Profile form renders with optional sections, consent gate, and Skip button')

  // 2. Saved profile summary renders Edit & Delete my profile actions
  const savedProfileCtx = {
    ...baseProfileCtx,
    profileId: '11111111-1111-4111-8111-111111111111',
    profile: {
      id: '11111111-1111-4111-8111-111111111111',
      nickname: 'Asha',
      age_group: '18_to_34',
      outdoor_activity_level: 'high',
      outdoor_time_band: 'over_3_hours',
      travel_mode: 'cycling',
      sensitive_data_consent: true,
      has_sensitive_data: true,
    },
  }
  const summaryHtml = renderToStaticMarkup(
    React.createElement(
      MemoryRouter,
      { initialEntries: ['/profile'] },
      React.createElement(
        ProfileContext.Provider,
        { value: savedProfileCtx },
        React.createElement(ProfilePage)
      )
    )
  )
  assert.ok(summaryHtml.includes('Edit profile'))
  assert.ok(summaryHtml.includes('Delete my profile'))
  assert.ok(!summaryHtml.includes('rescue inhaler'))
  console.log('PASS Saved profile renders Edit and Delete controls without leaking sensitive values')

  // 3. localStorage stores ONLY UUID (never sensitive fields) and delete clears on success
  store.clear()
  api.defaults.adapter = async (config) => {
    if (config.method === 'post' && config.url === '/api/v1/profile') {
      return {
        status: 201,
        data: {
          ok: true,
          data: {
            id: '22222222-2222-4222-8222-222222222222',
            outdoor_activity_level: 'high',
            sensitive_data_consent: true,
            has_sensitive_data: true,
          },
        },
        headers: {},
        config,
      }
    }
    if (config.method === 'delete') {
      return { status: 200, data: { ok: true }, headers: {}, config }
    }
    throw new Error(`Unexpected request: ${config.method} ${config.url}`)
  }

  const created = await profileService.createProfile({
    outdoor_activity_level: 'high',
    sensitive_data_consent: true,
    health_conditions: ['pollen'],
    medications: ['inhaler-xyz'],
  })
  profileService.setStoredProfileId(created.id)
  const storedValues = Array.from(store.entries()).flat().join(' ')
  assert.equal(profileService.getStoredProfileId(), '22222222-2222-4222-8222-222222222222')
  assert.ok(!storedValues.includes('pollen') && !storedValues.includes('inhaler-xyz'))
  await profileService.deleteProfile(created.id)
  profileService.clearStoredProfileId()
  assert.equal(profileService.getStoredProfileId(), null)
  console.log('PASS localStorage stores UUID only, never sensitive data, and clears on deletion')

  // 4. RecommendationsPage shows Tailored section ONLY when profile exists
  const locCtx = {
    location: { id: 'custom', name: 'Test', district: 'BLR', lat: 12.97, lng: 77.59 },
    locations: [],
    selectLocation: () => {},
    setManualCoordinates: () => {},
    requestGeolocation: () => {},
    geoStatus: 'idle',
    geoError: null,
    selectionVersion: 0,
  }
  const monCtx = {
    monitoring: {
      latitude: 12.97,
      longitude: 77.59,
      h3_index: '8760145b4ffffff',
      retrieved_at: new Date().toISOString(),
      weather: { temperature: { status: 'available', value: 28.0 } },
      air_quality: { 'pm2.5': { status: 'available', value: 15.0 } },
      risk: {
        air_pollution_risk: { overall_score: 25.0 },
        heat_stress_risk: { overall_score: 0.0 },
        compound_stress: { csi: 12.5 },
      },
    },
    loading: false,
    error: null,
    isStale: false,
    refresh: () => {},
  }

  const recNoProfileHtml = renderToStaticMarkup(
    React.createElement(
      MemoryRouter,
      { initialEntries: ['/recommendations'] },
      React.createElement(
        LocationContext.Provider,
        { value: locCtx },
        React.createElement(
          MonitoringContext.Provider,
          { value: monCtx },
          React.createElement(
            ProfileContext.Provider,
            { value: baseProfileCtx },
            React.createElement(RecommendationsPage)
          )
        )
      )
    )
  )
  assert.ok(!recNoProfileHtml.includes('Tailored for you'))
  assert.ok(recNoProfileHtml.includes('Smart Recommendation Engine'))
  console.log('PASS RecommendationsPage hides Tailored section without a profile')

  const recWithProfileHtml = renderToStaticMarkup(
    React.createElement(
      MemoryRouter,
      { initialEntries: ['/recommendations'] },
      React.createElement(
        LocationContext.Provider,
        { value: locCtx },
        React.createElement(
          MonitoringContext.Provider,
          { value: monCtx },
          React.createElement(
            ProfileContext.Provider,
            { value: savedProfileCtx },
            React.createElement(RecommendationsPage)
          )
        )
      )
    )
  )
  assert.ok(recWithProfileHtml.includes('Tailored for you'))
  assert.ok(
    recWithProfileHtml.includes(
      'General environmental guidance based on current environmental conditions and your optional preferences. Not medical advice.'
    )
  )
  console.log('PASS RecommendationsPage renders Tailored section and disclaimer when profile exists')
} finally {
  await vite.close()
}
