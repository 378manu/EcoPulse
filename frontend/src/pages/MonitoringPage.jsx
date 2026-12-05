import {
  ThermometerSun,
  Wind,
  Droplets,
  CloudRain,
  Sun,
  Clock,
  Database,
  AlertCircle,
} from 'lucide-react'
import { Card, CardContent } from '@/components/common/Card'
import { SectionTitle } from '@/components/common/SectionTitle'
import { LocationBar } from '@/components/common/LocationBar'
import { SkeletonLoader, StaleDataBanner } from '@/components/common/SkeletonLoader'
import { SnapshotBanner, SnapshotBadge } from '@/components/common/SnapshotNotice'
import { ErrorState } from '@/components/common/ErrorState'
import { EmptyState } from '@/components/common/EmptyState'
import { useLocationContext } from '@/hooks/locationContext'
import { useMonitoringContext } from '@/hooks/monitoringContext'
import { riskBadgeClasses, scoreLabel } from '@/lib/riskService'
import { cn } from '@/utils/cn'

const POLLUTANT_LABELS = {
  pm25: 'PM2.5',
  'pm2.5': 'PM2.5',
  pm10: 'PM10',
  no2: 'NO₂',
  co: 'CO',
  o3: 'O₃',
  so2: 'SO₂',
}

function formatPollutantName(name) {
  if (!name) return '—'
  return POLLUTANT_LABELS[String(name).toLowerCase()] || name
}

const BADGE_LABELS = {
  MEASURED: 'Measured',
  MODELLED: 'Modelled',
  FORECAST: 'Forecast',
  UNKNOWN: 'Unknown',
}

const BADGE_STYLES = {
  MEASURED: 'border-border-subtle text-text-primary bg-accent-light',
  MODELLED: 'border-border-subtle text-text-primary bg-accent-light',
  FORECAST: 'border-border-subtle text-text-primary bg-accent-light',
  UNKNOWN: 'border-border-subtle text-text-primary bg-accent-light/60',
}

function formatTimestamp(iso) {
  if (!iso) return 'Not available'
  try {
    const dt = new Date(iso)
    if (Number.isNaN(dt.getTime())) return iso
    return dt.toLocaleString()
  } catch {
    return iso
  }
}

function ConditionCard({ label, metric, icon: Icon, isSnapshot = false, snapshotCollectedAt = null, hasSnapshot = true }) {
  const available = metric && metric.status === 'available' && metric.value != null
  const mType = metric?.measurement_type || 'UNKNOWN'
  const badgeText = BADGE_LABELS[mType] || 'Unknown'

  return (
    <Card padded hover borderGradient>
      <CardContent className="space-y-3">
        <div className="flex items-start justify-between gap-2">
          <div className="flex items-center gap-2">
            <div className="flex items-center justify-center w-8 h-8 rounded-lg border border-border-subtle bg-accent-light/40 text-text-primary">
              {Icon && <Icon className="w-4 h-4" />}
            </div>
            <h3 className="text-xs font-semibold text-text-primary uppercase tracking-wider">{label}</h3>
          </div>
          <span
            className={cn(
              'inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-semibold tracking-wide',
              BADGE_STYLES[mType] || BADGE_STYLES.UNKNOWN
            )}
          >
            {badgeText}
          </span>
        </div>

        <div className="flex items-baseline gap-1.5">
          <span className={cn('text-2xl font-bold', available ? 'text-text-primary' : 'text-text-secondary')}>
            {available ? Number(metric.value).toFixed(1) : 'Not available'}
          </span>
          {available && metric?.unit && metric.unit !== 'dimensionless' && (
            <span className="text-xs text-text-secondary">{metric.unit}</span>
          )}
        </div>

        {isSnapshot && (
          <SnapshotBadge
            collectedAt={snapshotCollectedAt}
            hasSnapshot={hasSnapshot}
            isSnapshotMode={true}
            className="w-full justify-start"
          />
        )}

        <div className="space-y-1 pt-2 border-t border-border-subtle text-[11px] text-text-secondary">
          <div className="flex items-center gap-1.5 truncate">
            <Database className="w-3 h-3 shrink-0" />
            <span className="truncate">
              Source: {metric?.source_label || metric?.source || 'Not available'}
            </span>
          </div>
          <div className="flex items-center gap-1.5 truncate">
            <Clock className="w-3 h-3 shrink-0" />
            <span className="truncate">Time: {formatTimestamp(metric?.timestamp)}</span>
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

export function MonitoringPage() {
  const { dataSourceMode = 'live' } = useLocationContext()
  const { monitoring, loading, error, isStale, refresh } = useMonitoringContext()
  const isSnapshot = dataSourceMode === 'snapshot'
  const hasSnapshot = monitoring ? monitoring.has_snapshot !== false : true
  const snapshotCollectedAt = monitoring?.snapshot_collected_at || monitoring?.retrieved_at || null

  const weather = monitoring?.weather || {}
  const airQuality = monitoring?.air_quality || {}
  const airRisk = monitoring?.risk?.air_pollution_risk || null
  const aqiScore = airRisk?.overall_score
  const aqiAvailable = aqiScore != null && Number.isFinite(Number(aqiScore))
  const providerErrors = monitoring?.provider_errors || {}

  const conditionCards = [
    { key: 'temperature', label: 'Temperature', metric: weather.temperature, icon: ThermometerSun },
    {
      key: 'apparent_temperature',
      label: 'Apparent Temperature',
      metric: weather.apparent_temperature,
      icon: ThermometerSun,
    },
    { key: 'relative_humidity', label: 'Humidity', metric: weather.relative_humidity, icon: Droplets },
    { key: 'rainfall', label: 'Rainfall', metric: weather.rainfall, icon: CloudRain },
    { key: 'wind_speed', label: 'Wind Speed', metric: weather.wind_speed, icon: Wind },
    { key: 'uv_index', label: 'UV Index', metric: weather.uv_index, icon: Sun },
    { key: 'pm2.5', label: 'PM2.5', metric: airQuality['pm2.5'], icon: Wind },
    { key: 'pm10', label: 'PM10', metric: airQuality.pm10, icon: Wind },
    { key: 'no2', label: 'NO₂', metric: airQuality.no2, icon: Wind },
    { key: 'co', label: 'CO', metric: airQuality.co, icon: Wind },
    { key: 'o3', label: 'O₃', metric: airQuality.o3, icon: Wind },
    { key: 'so2', label: 'SO₂', metric: airQuality.so2, icon: Wind },
  ]

  return (
    <div className="space-y-6">
      <SectionTitle
        title="Location-Based Environmental Monitoring"
        subtitle="Current weather and Open-Meteo air quality readings"
      />

      <LocationBar h3Index={monitoring?.h3_index} loading={loading} onRefresh={refresh} />

      <SnapshotBanner monitoring={monitoring} isSnapshotMode={isSnapshot} />

      {!isSnapshot && isStale && <StaleDataBanner timestamp={monitoring?.retrieved_at} />}

      {loading ? (
        <SkeletonLoader rows={9} />
      ) : error ? (
        <Card padded>
          <ErrorState
            title="Monitoring data unavailable"
            description={error}
            onRetry={refresh}
          />
        </Card>
      ) : !monitoring ? (
        <Card padded>
          <EmptyState
            title="No monitoring data available"
            description="Choose a location or click Use my location to fetch environmental readings."
          />
        </Card>
      ) : (
        <>
          {(providerErrors.weather || providerErrors.air_quality) && (
            <div className="space-y-2">
              {providerErrors.weather && (
                <div className="flex items-center gap-2 rounded-lg border border-risk-very-high/30 bg-risk-very-high-tint px-3.5 py-2.5 text-xs font-medium text-risk-very-high">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>Weather provider error: {providerErrors.weather}</span>
                </div>
              )}
              {providerErrors.air_quality && (
                <div className="flex items-center gap-2 rounded-lg border border-risk-very-high/30 bg-risk-very-high-tint px-3.5 py-2.5 text-xs font-medium text-risk-very-high">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>Air quality provider error: {providerErrors.air_quality}</span>
                </div>
              )}
            </div>
          )}

          <Card padded borderGradient>
            <CardContent className="flex flex-wrap items-center justify-between gap-4">
              <div className="space-y-1.5">
                <div className="flex flex-wrap items-center gap-2">
                  <h3 className="text-sm font-semibold text-text-primary uppercase tracking-wider">
                    AQI (Air Quality Risk Index)
                  </h3>
                  <span className="inline-flex items-center rounded-full border border-border-subtle bg-accent-light px-2.5 py-0.5 text-[11px] font-semibold text-text-primary">
                    Modelled
                  </span>
                  <SnapshotBadge
                    collectedAt={snapshotCollectedAt}
                    hasSnapshot={hasSnapshot}
                    isSnapshotMode={isSnapshot}
                  />
                </div>
                <div className="flex flex-wrap items-baseline gap-2.5">
                  <span className="text-3xl font-bold text-text-primary">
                    {aqiAvailable ? Number(aqiScore).toFixed(1) : 'Not available'}
                  </span>
                  {aqiAvailable && (
                    <>
                      <span className="text-xs text-text-secondary">/ 100</span>
                      <span
                        className={cn(
                          'inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold',
                          riskBadgeClasses(aqiScore)
                        )}
                      >
                        {scoreLabel(aqiScore)}
                      </span>
                    </>
                  )}
                </div>
                <p className="text-xs text-text-secondary">
                  {aqiAvailable
                    ? `Main contributor: ${formatPollutantName(airRisk?.highest_contributor)} · Calculated from PM2.5, PM10, NO₂, CO, O₃, and SO₂ thresholds.`
                    : 'Insufficient air quality observations to calculate AQI score.'}
                </p>
              </div>
            </CardContent>
          </Card>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {conditionCards.map((item) => (
              <ConditionCard
                key={item.key}
                label={item.label}
                metric={item.metric}
                icon={item.icon}
                isSnapshot={isSnapshot}
                snapshotCollectedAt={snapshotCollectedAt}
                hasSnapshot={hasSnapshot}
              />
            ))}
          </div>
        </>
      )}
    </div>
  )
}

export default MonitoringPage
