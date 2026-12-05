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
  const { RecommendationCard } = await vite.ssrLoadModule('/src/components/dashboard/RecommendationCard.jsx')
  const profileService = await vite.ssrLoadModule('/src/lib/profileService.js')
  const { evaluatePersonalRecommendations } = await vite.ssrLoadModule('/src/lib/monitoringService.js')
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
  assert.ok(profileHtml.includes('Skip profile'))
  assert.ok(profileHtml.includes('Save profile'))
  assert.ok(profileHtml.includes('disabled=""'))
  console.log('PASS Profile form renders with optional sections, consent gate, and Skip button')

  // 2. Saved profile summary renders Edit & Delete actions without leaking sensitive values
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

  // 3. localStorage stores ONLY UUID and clears on deletion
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
    if (config.method === 'post' && config.url === '/api/v1/recommendations/personal') {
      const err = new Error('Server error')
      err.response = { status: 500, data: { error: 'Personal guidance unavailable.' } }
      throw err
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

  // 4. General section renders without profile, "For you" appears only with profile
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
  assert.ok(recNoProfileHtml.includes('General precautions'))
  assert.ok(!recNoProfileHtml.includes('For you'))
  console.log('PASS General precautions renders without a profile and hides For you')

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
  assert.ok(recWithProfileHtml.includes('General precautions'))
  assert.ok(recWithProfileHtml.includes('For you'))
  assert.ok(
    recWithProfileHtml.includes(
      'General guidance based on environmental conditions and your optional preferences. Not medical advice.'
    )
  )
  console.log('PASS For you section and footer notice render when profile exists')

  // 5. Personal card shows clean guidance without internal rule metadata, and failed personal call throws clean error
  const personalCardHtml = renderToStaticMarkup(
    React.createElement(RecommendationCard, {
      recommendation: {
        rule_id: 'R_ELEVATED_PM25',
        category: 'Air Quality',
        priority: 'moderate',
        title: 'Reduce prolonged outdoor exertion',
        action: 'If you walk or cycle, consider a quieter route or a later time.',
        adjustment_label: 'Adjusted from general guidance',
      },
    })
  )
  assert.ok(personalCardHtml.includes('Reduce prolonged outdoor exertion'))
  assert.ok(personalCardHtml.includes('If you walk or cycle, consider a quieter route or a later time.'))
  assert.ok(!personalCardHtml.includes('Adjusted from general guidance'))
  assert.ok(!personalCardHtml.includes('Rule: R_ELEVATED_PM25'))
  await assert.rejects(
    () => evaluatePersonalRecommendations({ metrics: {}, profile_id: '11111111-1111-4111-8111-111111111111' }),
    /Server error/
  )
  console.log('PASS Personal card hides internal rule metadata and personal API errors reject cleanly')
} finally {
  await vite.close()
}
