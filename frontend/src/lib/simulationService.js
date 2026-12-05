/**
 * Simulation API service for EcoPulse Digital Twin (Phase 6.4).
 *
 * Provides access to all eight backend simulation endpoints defined in
 * backend/app/api/routes/v1/simulation.py, mounted at
 * /api/v1/simulation (see backend/app/api/routes/v1/router.py).
 *
 * Design notes:
 * - Reuses the shared Axios instance from ./api. No second client, no
 *   hardcoded base URL.
 * - The backend simulation routes use FastAPI ``response_model`` and return
 *   the raw response model (NOT the {ok, data} envelope used by the legacy
 *   observation/ingestion routes). Response bodies are therefore preserved
 *   verbatim.
 * - HTTP errors are normalized into a consistent SimulationApiError and then
 *   re-thrown. Errors are never swallowed and no fabricated success value is
 *   ever returned.
 * - ``runScenario`` is synchronous; it awaits the full engine response. It
 *   also guards against accidental duplicate runs for the same scenario while
 *   a run is already in flight.
 */

import { api } from './api'

const PREFIX = '/api/v1/simulation'

// Longer per-request timeout for the synchronous simulation run. The engine
// aggregates observations and evaluates every target cell before returning,
// so the default 10s client timeout may be too short for large scenarios.
// This overrides config on the SAME shared Axios instance.
const RUN_TIMEOUT_MS = 120000

/**
 * Normalized error thrown for any failed simulation API call.
 * Preserves the HTTP status, the backend error message and the raw payload
 * so callers can react (e.g. show validation details) without losing context.
 */
export class SimulationApiError extends Error {
  constructor(message, { status = null, detail = null, payload = null, cause = null } = {}) {
    super(message)
    this.name = 'SimulationApiError'
    this.status = status
    this.detail = detail
    this.payload = payload
    if (cause) this.cause = cause
  }
}

/**
 * Extract a human-readable message from an Axios error, honoring both the
 * legacy envelope ({ok:false, error}) and FastAPI/HTTPException shapes
 * ({detail}) as well as Pydantic 422 validation arrays.
 */
function extractErrorMessage(error) {
  const body = error?.response?.data
  if (body && typeof body === 'object') {
    if (typeof body.error === 'string' && body.error) return body.error
    if (typeof body.detail === 'string' && body.detail) return body.detail
    if (Array.isArray(body.detail) && body.detail.length > 0) {
      const first = body.detail[0]
      if (first && typeof first.msg === 'string') return first.msg
    }
  }
  if (typeof error?.message === 'string' && error.message) return error.message
  return 'Simulation API request failed'
}

/**
 * Wrap a request promise: on success return the raw response body, on failure
 * throw a normalized SimulationApiError (never swallow, never fabricate).
 */
async function request(fn) {
  try {
    const response = await fn()
    return response?.data
  } catch (error) {
    // Re-throw genuine aborts untouched so callers can distinguish cancellation.
    if (error?.name === 'AbortError' || error?.code === 'ERR_CANCELED') {
      throw error
    }
    const status = error?.response?.status ?? null
    throw new SimulationApiError(extractErrorMessage(error), {
      status,
      detail: error?.response?.data?.detail ?? null,
      payload: error?.response?.data ?? null,
      cause: error,
    })
  }
}

/**
 * Create a new simulation scenario with interventions.
 * POST /api/v1/simulation/scenarios
 *
 * @param {object} data - ScenarioCreate payload
 * @param {string} data.name - Required scenario name
 * @param {string} [data.description] - Optional description
 * @param {string} [data.city='Bengaluru'] - City name
 * @param {number} [data.h3_resolution=7] - H3 resolution
 * @param {string[]} [data.target_h3_cells] - Target H3 cell indices
 * @param {object[]} [data.interventions] - Interventions list
 * @returns {Promise<object>} ScenarioResponse (raw backend body)
 */
export async function createScenario(data) {
  return request(() => api.post(`${PREFIX}/scenarios`, data))
}

/**
 * List simulation scenarios with pagination and optional status filter.
 * GET /api/v1/simulation/scenarios
 *
 * @param {object} [params]
 * @param {number} [params.skip=0] - Pagination offset (>=0)
 * @param {number} [params.limit=50] - Page size (1-200)
 * @param {string} [params.status] - Optional status filter (draft/active/archived)
 * @returns {Promise<object[]>} Array of ScenarioResponse objects
 */
export async function getScenarios({ skip = 0, limit = 50, status } = {}) {
  const params = { skip, limit }
  if (status) params.status = status
  return request(() => api.get(`${PREFIX}/scenarios`, { params }))
}

/**
 * Get a single scenario with its interventions.
 * GET /api/v1/simulation/scenarios/{scenarioId}
 *
 * @param {string} scenarioId - Scenario UUID
 * @returns {Promise<object>} ScenarioResponse
 */
export async function getScenario(scenarioId) {
  return request(() => api.get(`${PREFIX}/scenarios/${scenarioId}`))
}

// Tracks in-flight run promises per scenario to prevent accidental duplicate
// runs (e.g. from a double click) while a synchronous run is still executing.
const inFlightRuns = new Map()

/**
 * Execute a simulation run for the given scenario.
 * POST /api/v1/simulation/scenarios/{scenarioId}/run
 *
 * Synchronous: awaits the complete engine + persistence response. There is
 * no polling. Cell results must be fetched separately via getRunCells().
 *
 * If a run for the same scenarioId is already in flight, the existing promise
 * is returned instead of starting a second run.
 *
 * @param {string} scenarioId - Scenario UUID
 * @returns {Promise<object>} SimulationRunResponse (raw backend body)
 */
export async function runScenario(scenarioId) {
  if (inFlightRuns.has(scenarioId)) {
    return inFlightRuns.get(scenarioId)
  }
  const promise = request(() =>
    api.post(`${PREFIX}/scenarios/${scenarioId}/run`, undefined, {
      timeout: RUN_TIMEOUT_MS,
    }),
  ).finally(() => {
    inFlightRuns.delete(scenarioId)
  })
  inFlightRuns.set(scenarioId, promise)
  return promise
}

/**
 * List simulation runs for a scenario (paginated, newest first).
 * GET /api/v1/simulation/scenarios/{scenarioId}/runs
 *
 * @param {string} scenarioId - Scenario UUID
 * @param {object} [params]
 * @param {number} [params.skip=0] - Pagination offset (>=0)
 * @param {number} [params.limit=20] - Page size (1-100)
 * @returns {Promise<{runs: object[], total: number, limit: number, offset: number}>}
 */
export async function getScenarioRuns(scenarioId, { skip = 0, limit = 20 } = {}) {
  const params = { skip, limit }
  return request(() => api.get(`${PREFIX}/scenarios/${scenarioId}/runs`, { params }))
}

/**
 * Get a single simulation run with metadata.
 * GET /api/v1/simulation/runs/{runId}
 *
 * @param {string} runId - Run UUID
 * @returns {Promise<object>} SimulationRunResponse
 */
export async function getRun(runId) {
  return request(() => api.get(`${PREFIX}/runs/${runId}`))
}

/**
 * Get cell-level results for a simulation run (paginated).
 * GET /api/v1/simulation/runs/{runId}/cells
 *
 * @param {string} runId - Run UUID
 * @param {object} [params]
 * @param {number} [params.skip=0] - Pagination offset (>=0)
 * @param {number} [params.limit=50] - Page size (1-200)
 * @param {string} [params.readiness] - Optional readiness filter
 *        (baseline_available | partial_baseline | no_baseline)
 * @returns {Promise<object[]>} Array of CellResultResponse objects
 */
export async function getRunCells(runId, { skip = 0, limit = 50, readiness } = {}) {
  const params = { skip, limit }
  if (readiness) params.readiness = readiness
  return request(() => api.get(`${PREFIX}/runs/${runId}/cells`, { params }))
}

/**
 * Get simulation history summary for a scenario.
 * GET /api/v1/simulation/scenarios/{scenarioId}/history
 *
 * @param {string} scenarioId - Scenario UUID
 * @returns {Promise<object>} SimulationHistoryResponse
 */
export async function getScenarioHistory(scenarioId) {
  return request(() => api.get(`${PREFIX}/scenarios/${scenarioId}/history`))
}