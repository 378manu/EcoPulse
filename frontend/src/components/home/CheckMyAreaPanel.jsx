import {
  Check,
  Loader2,
  MapPin,
  RefreshCw,
} from 'lucide-react'
import { AreaLocationPicker } from '@/components/home/AreaLocationPicker'
import { riskBadgeClasses } from '@/lib/riskService'
import { cn } from '@/utils/cn'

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

function UnavailableNotice({ onRetry }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-panel-border-muted bg-panel-surface p-4 text-base text-panel-text">
      <span>This part is unavailable right now. Try again.</span>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="inline-flex items-center justify-center gap-1.5 min-h-[44px] rounded-lg border border-panel-text bg-transparent px-4 py-2 text-sm font-medium text-panel-text hover:bg-panel-hover-bg transition-colors cursor-pointer"
        >
          <RefreshCw className="w-4 h-4" />
          Try again
        </button>
      )}
    </div>
  )
}

function MetricCard({ label, subLabel, metric, extraText = null }) {
  const { text, unit } = formatMetricValue(metric)
  const badge = formatMeasurementBadge(metric?.measurement_type)
  const checkedAt = formatCheckedTime(metric?.timestamp)

  return (
    <div className="rounded-xl border border-panel-border bg-panel-surface p-4 flex flex-col justify-between gap-3">
      <div className="flex items-start justify-between gap-2">
        <div>
          <h4 className="text-base font-semibold text-panel-text">{label}</h4>
          {subLabel && <p className="text-xs text-panel-text-muted">{subLabel}</p>}
        </div>
        <span className="inline-flex items-center rounded-full border border-panel-border bg-panel-badge-bg px-2.5 py-0.5 text-xs font-medium text-panel-badge-text shrink-0">
          {badge}
        </span>
      </div>

      <div className="flex items-baseline gap-1.5">
        <span className="text-2xl font-bold text-panel-text">{text}</span>
        {unit && <span className="text-base text-panel-text-muted">{unit}</span>}
      </div>

      <div className="space-y-1 border-t border-panel-border-muted pt-2">
        {extraText && <p className="text-sm text-panel-text">{extraText}</p>}
        <p className="text-xs text-panel-text-muted">Checked: {checkedAt}</p>
      </div>
    </div>
  )
}

export function CheckMyAreaPanel({
  phase,
  isLoading,
  showPicker,
  setShowPicker,
  deniedMessage,
  checkedLocation,
  currentLocation,
  results,
  onSelectLocation,
  onRetry,
}) {
  if (phase === 'idle' && !showPicker && !results) {
    return null
  }

  const sameGeoCoords =
    checkedLocation?.source === 'geolocation' &&
    currentLocation?.source === 'geolocation' &&
    checkedLocation?.lat === currentLocation?.lat &&
    checkedLocation?.lng === currentLocation?.lng

  const activePlace = sameGeoCoords ? currentLocation : checkedLocation || currentLocation
  const displayPlace =
    activePlace?.exactAddress ||
    [activePlace?.name, activePlace?.district].filter(Boolean).join(', ') ||
    (activePlace?.lat != null && activePlace?.lng != null
      ? `${Number(activePlace.lat).toFixed(2)}, ${Number(activePlace.lng).toFixed(2)}`
      : 'Not available')

  const monitoringState = results?.monitoring
  const csiMapState = results?.csi
  const recState = results?.recommendations
  const explainState = results?.explanation

  const monitoring = monitoringState?.data || null
  const weather = monitoring?.weather || {}
  const airQuality = monitoring?.air_quality || {}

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
  const bothCsiFailed =
    monitoringState?.status === 'error' && (!csiMapState || csiMapState.status === 'error')

  const feelsLike = formatMetricValue(weather.apparent_temperature)
  const feelsLikeText =
    feelsLike.text === 'Not available'
      ? 'Feels like: Not available'
      : `Feels like ${feelsLike.text}${feelsLike.unit ? ` ${feelsLike.unit}` : ''}`

  const rainMetric = weather.rainfall
  const rainAvailable = rainMetric?.status === 'available' && rainMetric?.value != null
  const windMetric = weather.wind_speed
  const windAvailable = windMetric?.status === 'available' && windMetric?.value != null

  const recommendationsList = recState?.data?.recommendations || []

  const explainData = explainState?.data || null
  const explanationText =
    explainData?.ai_available && explainData?.explanation
      ? explainData.explanation
          .replace(/\s*This explanation is generated from EcoPulse data\. It is not medical advice\.\s*/gi, '')
          .trim()
      : null

  return (
    <section
      aria-live="polite"
      aria-label="Your area check results"
      className="space-y-4"
    >
      {showPicker && (
        <AreaLocationPicker
          deniedMessage={deniedMessage}
          currentLocation={currentLocation}
          onSelectLocation={onSelectLocation}
          onCancel={results ? () => setShowPicker(false) : null}
        />
      )}

      {isLoading && (
        <div
          role="status"
          className="results-panel-inverted flex items-center gap-3 rounded-xl border border-panel-border bg-panel-bg p-5 text-base font-medium text-panel-text shadow-panel"
        >
          <Loader2 className="w-5 h-5 animate-spin text-panel-text shrink-0" />
          <span>Checking the air and weather around you...</span>
        </div>
      )}

      {phase === 'done' && results && (
        <div className="results-panel-inverted rounded-2xl border border-panel-border bg-panel-bg p-5 sm:p-6 text-panel-text shadow-panel space-y-6">
          {/* Top retry row */}
          <div className="flex flex-wrap items-center justify-end gap-2">
            <button
              type="button"
              onClick={onRetry}
              className="inline-flex items-center justify-center gap-2 min-h-[44px] w-full sm:w-auto rounded-lg border border-panel-text bg-transparent px-4 py-2 text-base font-medium text-panel-text hover:bg-panel-hover-bg transition-colors cursor-pointer"
            >
              <RefreshCw className="w-4 h-4" />
              Try again
            </button>
          </div>

          {/* 1. Where you are */}
          <section aria-labelledby="check-where-heading" className="space-y-2 border-b border-panel-border pb-5">
            <h2 id="check-where-heading" className="text-xl font-bold text-panel-text">
              Where you are
            </h2>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <p className="inline-flex items-center gap-2 text-base text-panel-text font-medium">
                <MapPin className="w-4 h-4 text-panel-accent-icon shrink-0" />
                <span>{displayPlace}</span>
              </p>
              <button
                type="button"
                onClick={() => setShowPicker((prev) => !prev)}
                className="inline-flex items-center justify-center min-h-[44px] w-full sm:w-auto rounded-lg border border-panel-text bg-transparent px-4 py-2 text-base font-medium text-panel-text hover:bg-panel-hover-bg transition-colors cursor-pointer"
              >
                Change location
              </button>
            </div>
          </section>

          {/* 2. Your area today */}
          <section aria-labelledby="check-today-heading" className="space-y-3 border-b border-panel-border pb-5">
            <h2 id="check-today-heading" className="text-xl font-bold text-panel-text">
              Your area today
            </h2>
            {bothCsiFailed ? (
              <UnavailableNotice onRetry={onRetry} />
            ) : csiAvailable ? (
              <div className="rounded-xl border border-panel-border bg-panel-surface p-4 space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <p className="text-lg font-semibold text-panel-text">{csiPlainLabel}</p>
                  <span
                    className={cn(
                      'inline-flex items-center rounded-full border px-3 py-1 text-sm font-semibold',
                      riskBadgeClasses(csiObj.category || csiObj.csi)
                    )}
                  >
                    {csiObj.category || `${Number(csiObj.csi).toFixed(0)} / 100`}
                  </span>
                </div>
                <p className="text-xs text-panel-text-muted">
                  Prototype index. Not a medical score. (Score: {Number(csiObj.csi).toFixed(1)} / 100 · CSI)
                </p>
              </div>
            ) : (
              <div className="rounded-xl border border-panel-border-muted bg-panel-surface p-4 space-y-2">
                <p className="text-base font-semibold text-panel-text">
                  We cannot give an overall score right now
                </p>
                <p className="text-base text-panel-text">
                  {csiObj?.reason ||
                    (csiObj?.missing_components?.length
                      ? `Missing information for: ${csiObj.missing_components.join(', ')}.`
                      : 'Some local air or heat measurements are missing right now.')}
                </p>
                <p className="text-xs text-panel-text-muted">
                  Prototype index. Not a medical score.
                </p>
              </div>
            )}
          </section>

          {/* 3. What you should do */}
          <section aria-labelledby="check-do-heading" className="space-y-3 border-b border-panel-border pb-5">
            <h2 id="check-do-heading" className="text-xl font-bold text-panel-text">
              What you should do
            </h2>
            {recState?.status === 'error' ? (
              <UnavailableNotice onRetry={onRetry} />
            ) : recommendationsList.length > 0 ? (
              <ul className="space-y-3">
                {recommendationsList.map((rec) => (
                  <li
                    key={rec.rule_id || rec.rule_name || rec.title}
                    className="flex items-start gap-3 rounded-xl border border-panel-border bg-panel-surface p-4"
                  >
                    <span className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border border-panel-border bg-panel-check-bg text-panel-check-text">
                      <Check className="w-4 h-4 stroke-[2.5]" />
                    </span>
                    <div className="space-y-1">
                      <p className="text-base text-panel-text leading-relaxed">
                        {rec.action || rec.title}
                      </p>
                      {(rec.rule_name || rec.rule_id) && (
                        <p className="text-xs text-panel-text-muted">
                          {rec.rule_name || rec.rule_id}
                        </p>
                      )}
                    </div>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-base text-panel-text">
                No extra precautions needed for current conditions.
              </p>
            )}
          </section>

          {/* 4. The air and heat */}
          <section aria-labelledby="check-air-heat-heading" className="space-y-3 border-b border-panel-border pb-5">
            <h2 id="check-air-heat-heading" className="text-xl font-bold text-panel-text">
              The air and heat
            </h2>
            {monitoringState?.status === 'error' ? (
              <UnavailableNotice onRetry={onRetry} />
            ) : (
              <div className="grid gap-4 grid-cols-1 sm:grid-cols-2 lg:grid-cols-3">
                <MetricCard
                  label="Temperature"
                  metric={weather.temperature}
                  extraText={feelsLikeText}
                />
                <MetricCard label="Humidity" metric={weather.relative_humidity} />
                <MetricCard
                  label="Sun strength"
                  subLabel="UV index"
                  metric={weather.uv_index}
                />
                <MetricCard
                  label="Air quality"
                  subLabel="Fine dust (PM2.5)"
                  metric={airQuality['pm2.5']}
                />
                {rainAvailable && <MetricCard label="Rain" metric={rainMetric} />}
                {windAvailable && <MetricCard label="Wind" metric={windMetric} />}
              </div>
            )}
          </section>

          {/* 5. Quick explanation */}
          <section aria-labelledby="check-explain-heading" className="space-y-3">
            <h2 id="check-explain-heading" className="text-xl font-bold text-panel-text">
              Quick explanation
            </h2>
            {explanationText ? (
              <div className="rounded-xl border border-panel-border bg-panel-surface p-4 space-y-2">
                <p className="text-xs font-semibold text-panel-text-muted">
                  Generated from EcoPulse data.
                </p>
                <p className="text-base text-panel-text leading-relaxed whitespace-pre-line">
                  {explanationText}
                </p>
              </div>
            ) : (
              <p className="text-base text-panel-text rounded-xl border border-panel-border-muted bg-panel-surface p-4">
                Explanation unavailable right now
              </p>
            )}
          </section>

          {/* 6. Footer note */}
          <p className="text-base text-panel-text border-t border-panel-border pt-4">
            This is general information, not medical advice.
          </p>
        </div>
      )}
    </section>
  )
}

export default CheckMyAreaPanel
