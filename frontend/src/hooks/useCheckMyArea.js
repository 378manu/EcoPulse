import { useState, useCallback, useRef } from 'react'
import {
  evaluateRecommendations,
  explainEnvironmentalRisk,
  fetchMonitoringWithStoredFallback,
} from '@/lib/monitoringService'
import { fetchCompoundStress } from '@/lib/riskService'

const DEFAULT_SERVICES = {
  fetchMonitoring: fetchMonitoringWithStoredFallback,
  fetchCsi: fetchCompoundStress,
  evaluateRecommendations,
  explainRisk: explainEnvironmentalRisk,
}

function toRecommendationPayload(monitoring) {
  if (!monitoring) return null
  const metrics = {}
  for (const [k, m] of Object.entries(monitoring.weather || {})) {
    metrics[k] = m?.status === 'available' ? m.value : null
  }
  for (const [k, m] of Object.entries(monitoring.air_quality || {})) {
    metrics[k] = m?.status === 'available' ? m.value : null
  }
  return {
    metrics,
    air_risk_score: monitoring.risk?.air_pollution_risk?.overall_score ?? null,
    heat_risk_score: monitoring.risk?.heat_stress_risk?.overall_score ?? null,
    csi_score: monitoring.risk?.compound_stress?.csi ?? null,
  }
}

function errorMessage(err, fallback) {
  return err?.response?.data?.error || err?.response?.data?.detail || err?.message || fallback
}

/**
 * Execute the 4-call Check My Area flow cleanly using Promise.allSettled so
 * one endpoint failing never prevents the other results from rendering.
 */
export async function executeAreaCheck({
  latitude,
  longitude,
  services = DEFAULT_SERVICES,
  signal,
} = {}) {
  const api = { ...DEFAULT_SERVICES, ...services }

  const [monitoringRes, csiRes] = await Promise.allSettled([
    api.fetchMonitoring(latitude, longitude, { signal }),
    api.fetchCsi({ signal }),
  ])

  const monitoringState =
    monitoringRes.status === 'fulfilled'
      ? { status: 'ok', data: monitoringRes.value, error: null }
      : {
          status: 'error',
          data: null,
          error: errorMessage(monitoringRes.reason, 'Monitoring service unavailable.'),
        }

  const csiState =
    csiRes.status === 'fulfilled'
      ? { status: 'ok', data: csiRes.value, error: null }
      : {
          status: 'error',
          data: null,
          error: errorMessage(csiRes.reason, 'Overall score service unavailable.'),
        }

  if (monitoringState.status !== 'ok' || !monitoringState.data) {
    return {
      monitoring: monitoringState,
      csi: csiState,
      recommendations: {
        status: 'error',
        data: null,
        error: 'Recommendations unavailable without area conditions.',
      },
      explanation: {
        status: 'error',
        data: null,
        error: 'Explanation unavailable right now.',
      },
    }
  }

  const monitoringData = monitoringState.data
  const recPayload = toRecommendationPayload(monitoringData)

  const [recRes, explainRes] = await Promise.allSettled([
    api.evaluateRecommendations(recPayload, { signal }),
    api.explainRisk(monitoringData, { signal }),
  ])

  const recommendationsState =
    recRes.status === 'fulfilled'
      ? { status: 'ok', data: recRes.value, error: null }
      : {
          status: 'error',
          data: null,
          error: errorMessage(recRes.reason, 'Recommendations unavailable right now.'),
        }

  const explanationState =
    explainRes.status === 'fulfilled'
      ? { status: 'ok', data: explainRes.value, error: null }
      : {
          status: 'error',
          data: null,
          error: errorMessage(explainRes.reason, 'Explanation unavailable right now.'),
        }

  return {
    monitoring: monitoringState,
    csi: csiState,
    recommendations: recommendationsState,
    explanation: explanationState,
  }
}

export function useCheckMyArea({ locationContext, services } = {}) {
  const abortRef = useRef(null)
  const lastCoordsRef = useRef(null)

  const [phase, setPhase] = useState('idle') // idle | locating | loading | done
  const [showPicker, setShowPicker] = useState(false)
  const [deniedMessage, setDeniedMessage] = useState(null)
  const [checkedLocation, setCheckedLocation] = useState(null)
  const [results, setResults] = useState(null)

  const runForCoordinates = useCallback(
    async (lat, lng, meta = null) => {
      if (abortRef.current) abortRef.current.abort()
      const controller = typeof AbortController !== 'undefined' ? new AbortController() : null
      abortRef.current = controller
      lastCoordsRef.current = { lat, lng, meta }

      setPhase('loading')
      setShowPicker(false)
      setDeniedMessage(null)
      if (meta) setCheckedLocation(meta)

      try {
        const nextResults = await executeAreaCheck({
          latitude: lat,
          longitude: lng,
          services,
          signal: controller?.signal,
        })
        if (controller?.signal?.aborted) return
        setResults(nextResults)
        setPhase('done')
      } catch {
        if (controller?.signal?.aborted) return
        setPhase('done')
      }
    },
    [services]
  )

  const checkMyAreaNow = useCallback(async () => {
    if (!locationContext?.requestGeolocation) return
    setPhase('locating')
    setDeniedMessage(null)

    const geoOutcome = await locationContext.requestGeolocation()
    if (!geoOutcome?.ok || !geoOutcome.location) {
      setPhase(results ? 'done' : 'idle')
      setShowPicker(true)
      setDeniedMessage(
        geoOutcome?.message ||
          'Location access was refused. Type your city or pick a point on the map.'
      )
      return
    }

    const loc = geoOutcome.location
    await runForCoordinates(loc.lat, loc.lng, loc)
  }, [locationContext, results, runForCoordinates])

  const retry = useCallback(async () => {
    const target = lastCoordsRef.current
    if (target) {
      await runForCoordinates(target.lat, target.lng, target.meta)
      return
    }
    const loc = locationContext?.location
    if (loc?.lat != null && loc?.lng != null) {
      await runForCoordinates(loc.lat, loc.lng, loc)
    } else {
      await checkMyAreaNow()
    }
  }, [checkMyAreaNow, locationContext, runForCoordinates])

  return {
    phase,
    isLoading: phase === 'locating' || phase === 'loading',
    showPicker,
    setShowPicker,
    deniedMessage,
    checkedLocation,
    results,
    checkMyAreaNow,
    runForCoordinates,
    retry,
  }
}

export default useCheckMyArea
