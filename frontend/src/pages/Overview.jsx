import { useState, useEffect, useCallback, useRef } from 'react'
import {
  MapPin,
  Navigation,
  RefreshCw,
  ShieldAlert,
  Hexagon,
} from 'lucide-react'
import { SectionTitle } from '@/components/common/SectionTitle'
import { Card, CardContent } from '@/components/common/Card'
import { LoadingState } from '@/components/common/LoadingState'
import { ErrorState } from '@/components/common/ErrorState'
import { EmptyState } from '@/components/common/EmptyState'
import { CompoundStressCard } from '@/components/dashboard/CompoundStressCard'
import { RecommendationCard } from '@/components/dashboard/RecommendationCard'
import { LocationMonitoringCards } from '@/components/dashboard/LocationMonitoringCards'
import { AIExplanationCard } from '@/components/dashboard/AIExplanationCard'
import { EnvironmentalMap } from '@/components/maps/EnvironmentalMap'
import { useLocationContext } from '@/hooks/locationContext'
import { fetchLocationMonitoring } from '@/lib/monitoringService'

export function OverviewPage() {
  const {
    location,
    locations,
    selectLocation,
    setManualCoordinates,
    requestGeolocation,
    geoStatus,
    geoError,
    selectionVersion,
  } = useLocationContext()

  const [fetchState, setFetchState] = useState({
    key: null,
    monitoring: null,
    error: null,
  })
  const [refreshTick, setRefreshTick] = useState(0)
  const [coordEdits, setCoordEdits] = useState(null)
  const [coordError, setCoordError] = useState(null)
  const requestedGeoOnce = useRef(false)

  const coordKey = `${location.lat},${location.lng}`
  const activeKey = `${coordKey}#${refreshTick}`
  const manualLat = coordEdits?.key === coordKey ? coordEdits.lat : String(location.lat)
  const manualLng = coordEdits?.key === coordKey ? coordEdits.lng : String(location.lng)

  const loading = fetchState.key !== activeKey
  const monitoring = fetchState.key === activeKey ? fetchState.monitoring : null
  const error = fetchState.key === activeKey ? fetchState.error : null

  // Ask for browser geolocation once on initial mount
  useEffect(() => {
    if (!requestedGeoOnce.current) {
      requestedGeoOnce.current = true
      requestGeolocation()
    }
  }, [requestGeolocation])

  useEffect(() => {
    const controller = new AbortController()
    let active = true
    fetchLocationMonitoring(location.lat, location.lng, { signal: controller.signal })
      .then((result) => {
        if (active) {
          setFetchState({ key: activeKey, monitoring: result, error: null })
        }
      })
      .catch((err) => {
        if (!active || err?.name === 'CanceledError' || err?.name === 'AbortError') return
        const detail = err?.response?.data?.error || err?.response?.data?.detail || err?.message
        setFetchState({
          key: activeKey,
          monitoring: null,
          error: detail || 'Unable to load environmental monitoring data from the backend.',
        })
      })
    return () => {
      active = false
      controller.abort()
    }
  }, [activeKey, location.lat, location.lng])

  const loadMonitoring = useCallback(() => {
    setRefreshTick((t) => t + 1)
  }, [])

  const handleManualSubmit = (e) => {
    e.preventDefault()
    const ok = setManualCoordinates(manualLat, manualLng, 'Manual location')
    if (!ok) {
      setCoordError('Enter valid coordinates: latitude [-90, 90], longitude [-180, 180].')
      return
    }
    setCoordError(null)
    setCoordEdits(null)
  }

  const recommendations = monitoring?.recommendations?.recommendations || []
  const compoundStress = monitoring?.risk?.compound_stress || null

  return (
    <div className="space-y-6">
      <SectionTitle
        title="Environmental intelligence overview"
        subtitle={`Active location: ${location.name} (${location.lat.toFixed(4)}, ${location.lng.toFixed(4)})`}
        action={
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={requestGeolocation}
              disabled={geoStatus === 'requesting'}
              className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-subtle bg-emerald-subtle px-3 py-1.5 text-xs font-medium text-emerald-soft hover:bg-surface-3 transition-colors disabled:opacity-60"
            >
              <Navigation className="w-3.5 h-3.5" />
              {geoStatus === 'requesting' ? 'Locating…' : 'Use My Location'}
            </button>
            <button
              type="button"
              onClick={() => loadMonitoring()}
              disabled={loading}
              className="inline-flex items-center gap-1.5 rounded-lg border border-border-soft bg-surface-3 px-3 py-1.5 text-xs font-medium text-mist hover:bg-surface-2 transition-colors disabled:opacity-60"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
              Refresh
            </button>
          </div>
        }
      />

      {/* Non-medical tool disclosure */}
      <div className="flex items-start gap-2.5 rounded-lg border border-amber-soft bg-amber-soft px-4 py-3 text-xs text-amber">
        <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5" />
        <div>
          <span className="font-semibold">Not a medical tool:</span> EcoPulse 2.0 provides
          environmental monitoring, a prototype Combined Stress Index, and rule-based informational
          guidance only. It does not provide medical advice or diagnoses.
        </div>
      </div>

      {/* Geolocation fallback / Manual location picker */}
      <Card padded>
        <CardContent className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-xs font-medium text-mist">
              <MapPin className="w-4 h-4 text-emerald-soft" />
              <span>Location Selection</span>
              {geoStatus === 'granted' && (
                <span className="rounded-full border border-emerald-subtle bg-emerald-subtle px-2 py-0.5 text-[10px] text-emerald-soft">
                  Browser geolocation active
                </span>
              )}
              {(geoStatus === 'denied' || geoStatus === 'unavailable') && (
                <span className="rounded-full border border-amber-soft bg-amber-soft px-2 py-0.5 text-[10px] text-amber">
                  Manual location mode
                </span>
              )}
            </div>
            {monitoring?.h3_index && (
              <span className="inline-flex items-center gap-1 text-[11px] font-mono text-muted-soft">
                <Hexagon className="w-3.5 h-3.5 text-emerald-soft" />
                H3 Res 7: {monitoring.h3_index}
              </span>
            )}
          </div>

          {geoError && <p className="text-xs text-amber">{geoError}</p>}

          <div className="grid gap-3 md:grid-cols-12 items-end">
            <div className="md:col-span-5">
              <label className="block text-[11px] text-muted-soft mb-1" htmlFor="preset-location">
                Preset locations (coordinates only)
              </label>
              <select
                id="preset-location"
                value={location.id === 'custom' || location.id === 'geolocation' ? '' : location.id}
                onChange={(e) => {
                  if (e.target.value) selectLocation(e.target.value)
                }}
                className="w-full rounded-lg border border-border-soft bg-surface-3 px-3 py-2 text-xs text-mist focus:border-emerald focus:outline-none"
              >
                <option value="" disabled>
                  Select a preset location…
                </option>
                {locations.map((loc) => (
                  <option key={loc.id} value={loc.id}>
                    {loc.name} ({loc.district})
                  </option>
                ))}
              </select>
            </div>

            <form onSubmit={handleManualSubmit} className="md:col-span-7 grid grid-cols-1 sm:grid-cols-3 gap-2 items-end">
              <div>
                <label className="block text-[11px] text-muted-soft mb-1" htmlFor="manual-lat">
                  Latitude
                </label>
                <input
                  id="manual-lat"
                  type="number"
                  step="any"
                  value={manualLat}
                  onChange={(e) =>
                    setCoordEdits({ key: coordKey, lat: e.target.value, lng: manualLng })
                  }
                  className="w-full rounded-lg border border-border-soft bg-surface-3 px-3 py-2 text-xs text-mist focus:border-emerald focus:outline-none"
                />
              </div>
              <div>
                <label className="block text-[11px] text-muted-soft mb-1" htmlFor="manual-lng">
                  Longitude
                </label>
                <input
                  id="manual-lng"
                  type="number"
                  step="any"
                  value={manualLng}
                  onChange={(e) =>
                    setCoordEdits({ key: coordKey, lat: manualLat, lng: e.target.value })
                  }
                  className="w-full rounded-lg border border-border-soft bg-surface-3 px-3 py-2 text-xs text-mist focus:border-emerald focus:outline-none"
                />
              </div>
              <button
                type="submit"
                className="rounded-lg border border-border-soft bg-surface-3 px-3 py-2 text-xs font-medium text-mist hover:bg-surface-2 transition-colors"
              >
                Apply Coordinates
              </button>
            </form>
          </div>
          {coordError && <p className="text-xs text-rose">{coordError}</p>}
        </CardContent>
      </Card>

      {/* Main monitoring content */}
      {loading ? (
        <Card padded>
          <div className="flex items-center justify-center py-10">
            <LoadingState message="Fetching live Open-Meteo weather & air quality data…" />
          </div>
        </Card>
      ) : error ? (
        <Card padded>
          <ErrorState
            title="Environmental data unavailable"
            description={error}
            onRetry={() => loadMonitoring()}
          />
        </Card>
      ) : !monitoring ? (
        <Card padded>
          <EmptyState
            title="No monitoring data available"
            description="Select a location or click Refresh to query Open-Meteo environmental data."
          />
        </Card>
      ) : (
        <>
          <LocationMonitoringCards monitoring={monitoring} />

          <div className="grid gap-6 lg:grid-cols-12">
            <div className="lg:col-span-8 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-mist">
                  Neighbourhood H3 Risk Map (Resolution 7)
                </h3>
                <span className="text-[11px] text-muted-soft">
                  Stored observations aggregated by H3 cell
                </span>
              </div>
              <EnvironmentalMap
                center={[location.lat, location.lng]}
                latitude={location.lat}
                longitude={location.lng}
                kRing={1}
                zoom={12}
                height={320}
                recenterKey={`overview-${selectionVersion}-${location.lat}-${location.lng}`}
              />
            </div>

            <div className="lg:col-span-4 space-y-6">
              <CompoundStressCard compoundStress={compoundStress} />
            </div>
          </div>

          <AIExplanationCard monitoring={monitoring} />

          <section className="space-y-4">
            <SectionTitle
              title="Coordinated Smart Recommendations"
              subtitle={`Deterministic rule engine (${monitoring.recommendations?.config_version || 'rec-rules-v1'}) — every item shows its rule and threshold`}
            />
            {recommendations.length === 0 ? (
              <Card padded>
                <EmptyState
                  title="No recommendations generated"
                  description="No deterministic recommendation rules matched the current data."
                />
              </Card>
            ) : (
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {recommendations.map((rec) => (
                  <RecommendationCard key={rec.rule_id} recommendation={rec} />
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </div>
  )
}

export default OverviewPage
