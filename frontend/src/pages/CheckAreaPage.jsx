import { useState, useEffect, useCallback, useMemo } from 'react'
import { Link, useLocation, useSearchParams } from 'react-router-dom'
import {
  Check,
  ChevronDown,
  Loader2,
  MapPin,
  RefreshCw,
} from 'lucide-react'
import { AreaLocationPicker } from '@/components/home/AreaLocationPicker'
import { useLocationContext } from '@/hooks/locationContext'
import { executeAreaCheck } from '@/hooks/useCheckMyArea'
import { riskBadgeClasses } from '@/lib/riskService'
import { cn } from '@/utils/cn'

function parseCoord(raw, min, max) {
  if (raw == null || raw === '') return null
  const num = Number(raw)
  if (!Number.isFinite(num) || num < min || num > max) return null
  return num
}

function mapCsiPlainLabel(category, score) {
  const normalized = String(category || '').trim().toLowerCase()
  if (normalized === 'low') return 'Conditions look comfortable'
  if (normalized === 'moderate') return 'Take some care outdoors'
  if (normalized === 'elevated' || normalized === 'high') {
    return 'Consider limiting long outdoor activity'
  }
  if (normalized === 'very high' || normalized === 'very_high') {
    return 'Try to stay indoors when possible'
  }
  if (score != null && Number.isFinite(Number(score))) {
    const n = Number(score)
    if (n <= 20) return 'Conditions look comfortable'
    if (n <= 40) return 'Take some care outdoors'
    if (n <= 80) return 'Consider limiting long outdoor activity'
    return 'Try to stay indoors when possible'
  }
  return null
}

function formatMeasurementBadge(measurementType) {
  if (measurementType === 'MEASURED') return 'Measured'
  if (measurementType === 'MODELLED' || measurementType === 'FORECAST') return 'Model estimate'
  return 'Unknown'
}

function formatCheckedTime(iso) {
  if (!iso) return 'Not available'
  try {
    const d = new Date(iso)
    if (Number.isNaN(d.getTime())) return iso
    return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
  } catch {
    return iso
  }
}

function formatMetricValue(metric) {
  if (!metric || metric.status !== 'available' || metric.value == null) {
    return { text: 'Not available', unit: '' }
  }
  const num = Number(metric.value)
  if (!Number.isFinite(num)) {
    return { text: 'Not available', unit: '' }
  }
  const unit = metric.unit && metric.unit !== 'dimensionless' ? metric.unit : ''
  return { text: num.toFixed(1), unit }
}

function UnavailableCardNotice({ partLabel, onRetry }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-border-muted bg-background p-4 text-base text-text-primary">
      <span>{partLabel} is unavailable right now.</span>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="inline-flex items-center justify-center gap-1.5 min-h-[44px] rounded-lg border border-text-primary bg-transparent px-4 py-2 text-base font-medium text-text-primary hover:bg-accent-light transition-colors cursor-pointer"
        >
          <RefreshCw className="w-4 h-4" />
          Try again
        </button>
      )}
    </div>
  )
}

function ConditionMetricCard({ label, subLabel, metric, extraText = null }) {
  const { text, unit } = formatMetricValue(metric)
  const badge = formatMeasurementBadge(metric?.measurement_type)
  const checkedAt = formatCheckedTime(metric?.timestamp)

  return (
    <div className="rounded-xl border border-border-subtle bg-background p-4 flex flex-col justify-between gap-3">
      <div className="flex items-start justify-between gap-2">
        <div>
          <h3 className="text-base font-semibold text-text-primary">{label}</h3>
          {subLabel && <p className="text-xs text-text-secondary">{subLabel}</p>}
        </div>
        <span className="inline-flex items-center rounded-full border border-border-subtle bg-accent-light px-2.5 py-0.5 text-xs font-medium text-text-primary shrink-0">
          {badge}
        </span>
      </div>

      <div className="flex items-baseline gap-1.5">
        <span className="text-2xl font-bold text-text-primary">{text}</span>
        {unit && <span className="text-base text-text-secondary">{unit}</span>}
      </div>

      <div className="space-y-1 border-t border-border-muted pt-2">
        {extraText && <p className="text-sm text-text-primary">{extraText}</p>}
        <p className="text-xs text-text-secondary">Checked: {checkedAt}</p>
      </div>
    </div>
  )
}

export function CheckAreaPage({
  areaCheckServices,
  initialResults = null,
  initialDenied = false,
} = {}) {
  const [searchParams, setSearchParams] = useSearchParams()
  const routerLocation = useLocation()
  const { location: ctxLocation, selectLocation, setManualCoordinates } = useLocationContext()

  const deniedParam = searchParams.get('denied') === '1' || initialDenied
  const queryLat = parseCoord(searchParams.get('lat'), -90, 90)
  const queryLon = parseCoord(searchParams.get('lon') ?? searchParams.get('lng'), -180, 180)

  const [manualOverride, setManualOverride] = useState(null)
  const [pickerOpen, setPickerOpen] = useState(false)
  const [reloadTick, setReloadTick] = useState(0)

  const targetCoords = useMemo(() => {
    if (manualOverride) return manualOverride
    if (queryLat != null && queryLon != null) {
      return { lat: queryLat, lng: queryLon }
    }
    if (!deniedParam && ctxLocation?.lat != null && ctxLocation?.lng != null) {
      return { lat: ctxLocation.lat, lng: ctxLocation.lng }
    }
    return null
  }, [manualOverride, queryLat, queryLon, deniedParam, ctxLocation])

  const targetKey = targetCoords
    ? `${targetCoords.lat.toFixed(5)},${targetCoords.lng.toFixed(5)}#${reloadTick}`
    : null

  const [checkState, setCheckState] = useState(() =>
    initialResults
      ? { key: targetKey || 'initial', results: initialResults }
      : { key: null, results: null }
  )

  useEffect(() => {
    if (!targetCoords || !targetKey || initialResults) return undefined
    const controller = typeof AbortController !== 'undefined' ? new AbortController() : null
    let active = true

    executeAreaCheck({
      latitude: targetCoords.lat,
      longitude: targetCoords.lng,
      services: areaCheckServices,
      signal: controller?.signal,
    }).then((nextResults) => {
      if (!active || controller?.signal?.aborted) return
      setCheckState({ key: targetKey, results: nextResults })
    })

    return () => {
      active = false
      controller?.abort()
    }
  }, [targetKey, targetCoords, areaCheckServices, initialResults])

  const isLoading = Boolean(targetKey) && checkState.key !== targetKey
  const results = checkState.key === targetKey || initialResults ? checkState.results : null
  const showDeniedNotice = deniedParam && !manualOverride && queryLat == null
  const showPicker = pickerOpen || showDeniedNotice

  const deniedMessage = showDeniedNotice
    ? routerLocation.state?.deniedMessage ||
      'Location permission was refused. Type your city or pick a point on the map.'
    : null

  const activePlace = useMemo(() => {
    if (manualOverride?.meta) return manualOverride.meta
    if (
      routerLocation.state?.location &&
      targetCoords &&
      Math.abs(routerLocation.state.location.lat - targetCoords.lat) < 0.0005 &&
      Math.abs(routerLocation.state.location.lng - targetCoords.lng) < 0.0005
    ) {
      if (
        ctxLocation?.source === 'geolocation' &&
        ctxLocation?.exactAddress &&
        Math.abs(ctxLocation.lat - targetCoords.lat) < 0.0005 &&
        Math.abs(ctxLocation.lng - targetCoords.lng) < 0.0005
      ) {
        return ctxLocation
      }
      return routerLocation.state.location
    }
    if (
      ctxLocation &&
      targetCoords &&
      Math.abs(ctxLocation.lat - targetCoords.lat) < 0.0005 &&
      Math.abs(ctxLocation.lng - targetCoords.lng) < 0.0005
    ) {
      return ctxLocation
    }
    if (targetCoords) {
      return {
        lat: targetCoords.lat,
        lng: targetCoords.lng,
        name: `${targetCoords.lat.toFixed(2)}, ${targetCoords.lng.toFixed(2)}`,
      }
    }
    return ctxLocation
  }, [manualOverride, routerLocation.state, targetCoords, ctxLocation])

  const displayPlace =
    activePlace?.exactAddress ||
    [activePlace?.name, activePlace?.district].filter(Boolean).join(', ') ||
    (targetCoords
      ? `${Number(targetCoords.lat).toFixed(2)}, ${Number(targetCoords.lng).toFixed(2)}`
      : 'Not available')

  const handleSelectManualArea = useCallback(
    (lat, lng, meta) => {
      if (meta?.id && meta.source === 'preset') {
        selectLocation(meta.id)
      } else if (setManualCoordinates) {
        setManualCoordinates(lat, lng, meta?.name || 'Selected area', {
          district: meta?.district,
          exactAddress: meta?.exactAddress,
          source: 'manual',
        })
      }
      setPickerOpen(false)
      setManualOverride({ lat, lng, meta })
      setSearchParams({ lat: String(lat), lon: String(lng) }, { replace: true })
    },
    [selectLocation, setManualCoordinates, setSearchParams]
  )

  const handleRetry = useCallback(() => {
    setReloadTick((t) => t + 1)
  }, [])

  const monitoringState = results?.monitoring
  const csiMapState = results?.csi
  const recState = results?.recommendations
  const explainState = results?.explanation

  const monitoring = monitoringState?.data || null
  const weather = monitoring?.weather || {}
  const airQuality = monitoring?.air_quality || {}

  const backendDown =
    Boolean(results) &&
    monitoringState?.status === 'error' &&
    (!csiMapState || csiMapState.status === 'error')

  // Use backend CSI strictly from monitoring or compound-stress cell lookup (never calculated in React)
  const monitoringCsi = monitoring?.risk?.compound_stress || null
  const mapCsiEntry =
    monitoring?.h3_index && csiMapState?.data ? csiMapState.data[monitoring.h3_index] : null

  const csiObj =
    monitoringCsi?.valid && monitoringCsi?.csi != null
      ? monitoringCsi
      : mapCsiEntry?.csi != null
        ? { ...mapCsiEntry, valid: true }
        : monitoringCsi

  const csiAvailable = Boolean(csiObj?.valid && csiObj?.csi != null)
  const csiPlainLabel = csiAvailable ? mapCsiPlainLabel(csiObj.category, csiObj.csi) : null

  const feelsLike = formatMetricValue(weather.apparent_temperature)
  const feelsLikeText =
    feelsLike.text === 'Not available'
      ? 'Feels like: Not available'
      : `Feels like ${feelsLike.text}${feelsLike.unit ? ` ${feelsLike.unit}` : ''}`

  const recommendationsList = recState?.data?.recommendations || []
  const explainData = explainState?.data || null
  const explanationText =
    explainData?.ai_available && explainData?.explanation
      ? explainData.explanation
          .replace(/\s*This explanation is generated from EcoPulse data\. It is not medical advice\.\s*/gi, '')
          .trim()
      : null

  const provenanceRows = []
  const seenSources = new Set()
  for (const [key, metric] of [...Object.entries(weather), ...Object.entries(airQuality)]) {
    if (!metric) continue
    const sourceText = metric.source_label || metric.source
    const ts = metric.timestamp ? new Date(metric.timestamp).toLocaleString() : 'Not available'
    const badge = formatMeasurementBadge(metric.measurement_type)
    const rowKey = `${sourceText || key}|${badge}|${ts}`
    if (!seenSources.has(rowKey)) {
      seenSources.add(rowKey)
      provenanceRows.push({
        label: sourceText || key,
        badge,
        timestamp: ts,
      })
    }
  }

  return (
    <div className="space-y-6" aria-live="polite">
      {/* 1. Back link */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          to="/"
          className="inline-flex items-center justify-center min-h-[44px] rounded-lg border border-text-primary bg-transparent px-4 py-2 text-base font-medium text-text-primary hover:bg-accent-light transition-colors"
        >
          ← Back to home
        </Link>

        {results && (
          <button
            type="button"
            onClick={handleRetry}
            className="inline-flex items-center justify-center gap-2 min-h-[44px] w-full sm:w-auto rounded-lg border border-text-primary bg-transparent px-4 py-2 text-base font-medium text-text-primary hover:bg-accent-light transition-colors cursor-pointer"
          >
            <RefreshCw className="w-4 h-4" />
            Try again
          </button>
        )}
      </div>

      {/* 2. Where you are */}
      <section
        aria-labelledby="check-where-heading"
        className="rounded-2xl border border-border-subtle bg-surface p-5 sm:p-6 shadow-card space-y-4"
      >
        <h2 id="check-where-heading" className="text-xl sm:text-2xl font-bold text-text-primary">
          Where you are
        </h2>

        <div className="flex flex-wrap items-center justify-between gap-3">
          <p className="inline-flex items-center gap-2 text-base text-text-primary font-medium">
            <MapPin className="w-5 h-5 text-accent-green shrink-0" />
            <span>{showDeniedNotice ? 'Location not set yet' : displayPlace}</span>
          </p>

          <button
            type="button"
            onClick={() => setPickerOpen((prev) => !prev)}
            className="inline-flex items-center justify-center min-h-[44px] w-full sm:w-auto rounded-lg border border-text-primary bg-transparent px-4 py-2 text-base font-medium text-text-primary hover:bg-accent-light transition-colors cursor-pointer"
          >
            Change location
          </button>
        </div>

        {showPicker && (
          <AreaLocationPicker
            deniedMessage={deniedMessage}
            currentLocation={activePlace}
            onSelectLocation={handleSelectManualArea}
            onCancel={showDeniedNotice ? null : () => setPickerOpen(false)}
          />
        )}
      </section>

      {isLoading && (
        <div
          role="status"
          className="flex items-center gap-3 rounded-2xl border border-border-subtle bg-surface p-5 text-base font-medium text-text-primary shadow-card"
        >
          <Loader2 className="w-5 h-5 animate-spin text-text-primary shrink-0" />
          <span>Checking the air and weather around you...</span>
        </div>
      )}

      {!isLoading && backendDown && (
        <section
          aria-label="Connection error"
          className="rounded-2xl border border-risk-very-high/30 bg-surface p-6 shadow-card space-y-4"
        >
          <p className="text-lg font-semibold text-text-primary">
            We could not reach EcoPulse right now. Try again in a moment.
          </p>
          <button
            type="button"
            onClick={handleRetry}
            className="inline-flex items-center justify-center gap-2 min-h-[44px] w-full sm:w-auto rounded-lg bg-accent-green px-5 py-2.5 text-base font-semibold text-on-accent hover:opacity-90 transition-opacity cursor-pointer"
          >
            <RefreshCw className="w-4 h-4" />
            Try again
          </button>
        </section>
      )}

      {!isLoading && results && !backendDown && (
        <>
          {/* 3. Your area today */}
          <section
            aria-labelledby="check-today-heading"
            className="rounded-2xl border border-border-subtle bg-surface p-5 sm:p-6 shadow-card space-y-3"
          >
            <h2 id="check-today-heading" className="text-xl sm:text-2xl font-bold text-text-primary">
              Your area today
            </h2>

            {csiAvailable ? (
              <div className="rounded-xl border border-border-subtle bg-background p-4 space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <p className="text-lg font-semibold text-text-primary">{csiPlainLabel}</p>
                  <span
                    className={cn(
                      'inline-flex items-center rounded-full border px-3 py-1 text-sm font-semibold',
                      riskBadgeClasses(csiObj.category || csiObj.csi)
                    )}
                  >
                    {csiObj.category || `${Number(csiObj.csi).toFixed(0)} / 100`}
                  </span>
                </div>
                <p className="text-xs text-text-secondary">
                  Prototype index. Not a medical score. (CSI: {Number(csiObj.csi).toFixed(1)} / 100)
                </p>
              </div>
            ) : (
              <div className="rounded-xl border border-border-muted bg-background p-4 space-y-2">
                <p className="text-base font-semibold text-text-primary">
                  We cannot give an overall score right now
                </p>
                <p className="text-base text-text-primary">
                  {csiObj?.reason ||
                    (csiObj?.missing_components?.length
                      ? `Missing measurements: ${csiObj.missing_components.join(', ')}.`
                      : 'Some local air or heat measurements are missing right now.')}
                </p>
                <p className="text-xs text-text-secondary">
                  Prototype index. Not a medical score.
                </p>
              </div>
            )}
          </section>

          {/* 4. What you should do */}
          <section
            aria-labelledby="check-do-heading"
            className="rounded-2xl border border-border-subtle bg-surface p-5 sm:p-6 shadow-card space-y-4"
          >
            <h2 id="check-do-heading" className="text-xl sm:text-2xl font-bold text-text-primary">
              What you should do
            </h2>

            {recState?.status === 'error' ? (
              <UnavailableCardNotice partLabel="Recommendations" onRetry={handleRetry} />
            ) : recommendationsList.length > 0 ? (
              <ul className="space-y-3">
                {recommendationsList.map((rec) => (
                  <li
                    key={rec.rule_id || rec.rule_name || rec.title}
                    className="flex items-start gap-3 rounded-xl border border-border-subtle bg-background p-4"
                  >
                    <span className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-accent-light text-text-primary">
                      <Check className="w-4 h-4 stroke-[2.5]" />
                    </span>
                    <div className="space-y-1">
                      <p className="text-base text-text-primary leading-relaxed">
                        {rec.action || rec.title}
                      </p>
                      {(rec.rule_name || rec.rule_id) && (
                        <p className="text-xs text-text-secondary">
                          {rec.rule_name || rec.rule_id}
                        </p>
                      )}
                    </div>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-base text-text-primary">
                No special precautions are needed right now.
              </p>
            )}
          </section>

          {/* 5. The air and heat */}
          <section
            aria-labelledby="check-air-heat-heading"
            className="rounded-2xl border border-border-subtle bg-surface p-5 sm:p-6 shadow-card space-y-4"
          >
            <h2 id="check-air-heat-heading" className="text-xl sm:text-2xl font-bold text-text-primary">
              The air and heat
            </h2>

            {monitoringState?.status === 'error' ? (
              <UnavailableCardNotice partLabel="Air and weather readings" onRetry={handleRetry} />
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <ConditionMetricCard
                  label="Temperature"
                  metric={weather.temperature}
                  extraText={feelsLikeText}
                />
                <ConditionMetricCard label="Humidity" metric={weather.relative_humidity} />
                <ConditionMetricCard
                  label="Sun strength"
                  subLabel="UV"
                  metric={weather.uv_index}
                />
                <ConditionMetricCard
                  label="Air quality"
                  subLabel="Fine dust · PM2.5"
                  metric={airQuality['pm2.5']}
                />
                <ConditionMetricCard label="Rain" metric={weather.rainfall} />
                <ConditionMetricCard label="Wind" metric={weather.wind_speed} />
              </div>
            )}
          </section>

          {/* 6. Quick explanation */}
          <section
            aria-labelledby="check-explain-heading"
            className="rounded-2xl border border-border-subtle bg-surface p-5 sm:p-6 shadow-card space-y-4"
          >
            <h2 id="check-explain-heading" className="text-xl sm:text-2xl font-bold text-text-primary">
              Quick explanation
            </h2>

            {explanationText ? (
              <div className="rounded-xl border border-border-subtle bg-background p-4 space-y-2">
                <p className="text-xs font-semibold text-text-secondary">
                  Generated from EcoPulse data. Not medical advice.
                </p>
                <p className="text-base text-text-primary leading-relaxed whitespace-pre-line">
                  {explanationText}
                </p>
              </div>
            ) : (
              <p className="text-base text-text-primary rounded-xl border border-border-muted bg-background p-4">
                Explanation unavailable right now
              </p>
            )}
          </section>

          {/* 7. Where this came from */}
          <section
            aria-labelledby="check-sources-heading"
            className="rounded-2xl border border-border-subtle bg-surface p-5 sm:p-6 shadow-card"
          >
            <details className="group">
              <summary
                id="check-sources-heading"
                className="flex items-center justify-between gap-2 min-h-[44px] cursor-pointer text-xl font-bold text-text-primary list-none"
              >
                <span>Where this came from</span>
                <ChevronDown className="w-5 h-5 text-text-primary transition-transform group-open:rotate-180" />
              </summary>

              <div className="mt-4 space-y-2 border-t border-border-muted pt-3 text-xs text-text-secondary">
                {monitoring?.h3_index && (
                  <p>
                    Area grid cell (H3):{' '}
                    <code className="font-mono text-text-primary">{monitoring.h3_index}</code>
                  </p>
                )}
                {monitoring?.retrieved_at && (
                  <p>Checked at: {new Date(monitoring.retrieved_at).toLocaleString()}</p>
                )}
                {provenanceRows.length > 0 ? (
                  <ul className="space-y-1.5">
                    {provenanceRows.map((row) => (
                      <li key={`${row.label}-${row.badge}-${row.timestamp}`}>
                        <span className="font-medium text-text-primary">{row.label}</span> (
                        {row.badge}) · {row.timestamp}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p>Source details unavailable right now.</p>
                )}
              </div>
            </details>
          </section>
        </>
      )}

      {/* 8. Footer */}
      <p className="text-base text-text-primary pt-1">
        This is general information, not medical advice.
      </p>
    </div>
  )
}

export default CheckAreaPage
