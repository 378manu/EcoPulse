import assert from 'node:assert/strict'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { MemoryRouter } from 'react-router-dom'
import { createServer } from 'vite'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const frontendRoot = path.resolve(__dirname, '..')

// Provide minimal browser globals so leaflet/react-leaflet modules can load in Node SSR.
if (typeof globalThis.window === 'undefined') {
  globalThis.window = {
    location: { href: 'http://localhost/' },
    addEventListener() {},
    removeEventListener() {},
    matchMedia: () => ({
      matches: false,
      addEventListener() {},
      removeEventListener() {},
      addListener() {},
      removeListener() {},
    }),
    devicePixelRatio: 1,
  }
}
if (typeof globalThis.document === 'undefined') {
  const createEl = () => ({
    style: {},
    className: '',
    classList: { add() {}, remove() {}, contains: () => false },
    setAttribute() {},
    getAttribute: () => null,
    appendChild() {},
    removeChild() {},
    addEventListener() {},
    removeEventListener() {},
    getBoundingClientRect: () => ({ top: 0, left: 0, width: 0, height: 0 }),
  })
  globalThis.document = {
    createElement: createEl,
    createElementNS: createEl,
    documentElement: createEl(),
    body: createEl(),
    addEventListener() {},
    removeEventListener() {},
  }
}
if (typeof globalThis.navigator === 'undefined') {
  globalThis.navigator = { userAgent: 'node', platform: 'node' }
}

const ROUTES_TO_CHECK = [
  { path: '/', expectedText: 'Understand your neighbourhood' },
  { path: '/check', expectedText: 'Back to home' },
  { path: '/monitoring', expectedText: 'not a medical tool' },
  { path: '/recommendations', expectedText: 'not a medical tool' },
  { path: '/risk-map', expectedText: 'not a medical tool' },
  { path: '/csi', expectedText: 'not a medical tool' },
  { path: '/explanation', expectedText: 'not a medical tool' },
  { path: '/profile', expectedText: 'Your profile is optional.' },
]

const vite = await createServer({
  root: frontendRoot,
  server: { middlewareMode: true },
  appType: 'custom',
  logLevel: 'silent',
})

try {
  const { default: App } = await vite.ssrLoadModule('/src/App.jsx')

  for (const route of ROUTES_TO_CHECK) {
    const element = React.createElement(
      MemoryRouter,
      { initialEntries: [route.path] },
      React.createElement(App),
    )
    const html = renderToStaticMarkup(element)
    assert.ok(html.length > 0, `Route ${route.path} rendered empty output`)
    assert.ok(
      html.includes(route.expectedText),
      `Route ${route.path} output missing "${route.expectedText}"`,
    )
    assert.ok(
      !html.includes('Something went wrong rendering EcoPulse'),
      `Route ${route.path} triggered ErrorBoundary`,
    )
    console.log(`PASS route ${route.path} (${html.length} bytes)`)
  }
} finally {
  await vite.close()
}
