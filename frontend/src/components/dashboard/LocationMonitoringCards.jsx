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
import { Card, CardHeader, CardTitle, CardContent } from '@/components/common/Card'
import { cn } from '@/utils/cn'

const TYPE_BADGE_STYLES = {
  MEASURED: 'border-emerald-subtle text-emerald-soft bg-emerald-subtle',
  MODELLED: 'border-amber-soft text-amber bg-amber-soft',
  FORECAST: 'border-sky-500/30 text-sky-300 bg-sky-500/10',
  UNKNOWN: 'border-border-soft text-muted-soft bg-surface-3',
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

function MetricRow({ label, metric, icon: Icon }) {
  const available = metric && metric.status === 'available' && metric.value != null
  const displayValue = available ? Number(metric.value).toFixed(1) : 'Not available'
  const mType = metric?.measurement_type || 'UNKNOWN'

  return (
    <div className="flex items-center justify-between gap-2 rounded-lg border border-border-soft bg-surface-2 px-3 py-2.5">
      <div className="flex items-center gap-2 min-w-0">
        {Icon && <Icon className="w-4 h-4 text-muted shrink-0" />}
        <div className="min-w-0">
          <p className="text-xs font-medium text-mist truncate">{label}</p>
          <p className="text-[10px] text-muted-soft truncate">
            {metric?.source || 'Source unknown'}
          </p>
        </div>
      </div>
      <div className="text-right shrink-0">
        <p className={cn('text-sm font-semibold', available ? 'text-mist' : 'text-muted-soft')}>
          {displayValue}{' '}
          {available && metric?.unit && metric.unit !== 'dimensionless' && (
            <span className="text-[11px] font-normal text-muted">{metric.unit}</span>
          )}
        </p>
        <span
          className={cn(
            'inline-block rounded-full border px-1.5 py-0.5 text-[9px] font-semibold uppercase tracking-wider',
            TYPE_BADGE_STYLES[mType] || TYPE_BADGE_STYLES.UNKNOWN
          )}
        >
          {mType}
        </span>
      </div>
    </div>
  )
}

function CardProvenanceFooter({ metrics }) {
  const firstAvailable = Object.values(metrics || {}).find(
    (m) => m && m.status === 'available' && m.timestamp
  )
  const sourceLabel =
    firstAvailable?.source_label || firstAvailable?.source || 'Open-Meteo'
  const timestamp = formatTimestamp(firstAvailable?.timestamp)

  return (
    <div className="mt-4 pt-3 border-t border-border-soft flex flex-wrap items-center justify-between gap-2 text-[11px] text-muted-soft">
      <span className="inline-flex items-center gap-1">
        <Database className="w-3 h-3 shrink-0" />
        <span>Source: {sourceLabel}</span>
      </span>
      <span className="inline-flex items-center gap-1">
        <Clock className="w-3 h-3 shrink-0" />
        <span>Updated: {timestamp}</span>
      </span>
    </div>
  )
}

export function LocationMonitoringCards({ monitoring }) {
  const weather = monitoring?.weather || {}
  const airQuality = monitoring?.air_quality || {}
  const errors = monitoring?.provider_errors || {}

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Card padded borderGradient>
        <CardHeader className="mb-3 flex items-start justify-between gap-2">
          <div>
            <CardTitle>Current Weather Conditions</CardTitle>
            <p className="text-xs text-muted">
              Open-Meteo NWP weather model for ({monitoring.latitude.toFixed(4)},{' '}
              {monitoring.longitude.toFixed(4)})
            </p>
          </div>
          <ThermometerSun className="w-5 h-5 text-amber shrink-0" />
        </CardHeader>
        <CardContent>
          {errors.weather && (
            <div className="mb-3 flex items-center gap-2 rounded-lg border border-rose-soft bg-rose-soft px-3 py-2 text-xs text-rose">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>Weather provider unavailable: {errors.weather}</span>
            </div>
          )}
          <div className="grid gap-2.5 sm:grid-cols-2">
            <MetricRow label="Temperature" metric={weather.temperature} icon={ThermometerSun} />
            <MetricRow
              label="Apparent Temp"
              metric={weather.apparent_temperature}
              icon={ThermometerSun}
            />
            <MetricRow label="Humidity" metric={weather.relative_humidity} icon={Droplets} />
            <MetricRow label="Rainfall" metric={weather.rainfall} icon={CloudRain} />
            <MetricRow label="Wind Speed" metric={weather.wind_speed} icon={Wind} />
            <MetricRow label="UV Index" metric={weather.uv_index} icon={Sun} />
          </div>
          <CardProvenanceFooter metrics={weather} />
        </CardContent>
      </Card>

      <Card padded borderGradient>
        <CardHeader className="mb-3 flex items-start justify-between gap-2">
          <div>
            <CardTitle>Air Quality (Model-Based)</CardTitle>
            <p className="text-xs text-muted">
              Open-Meteo CAMS atmospheric model — not an official sensor measurement
            </p>
          </div>
          <Wind className="w-5 h-5 text-emerald-soft shrink-0" />
        </CardHeader>
        <CardContent>
          {errors.air_quality && (
            <div className="mb-3 flex items-center gap-2 rounded-lg border border-rose-soft bg-rose-soft px-3 py-2 text-xs text-rose">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>Air quality provider unavailable: {errors.air_quality}</span>
            </div>
          )}
          <div className="grid gap-2.5 sm:grid-cols-2">
            <MetricRow label="PM2.5" metric={airQuality['pm2.5']} icon={Wind} />
            <MetricRow label="PM10" metric={airQuality.pm10} icon={Wind} />
            <MetricRow label="NO₂" metric={airQuality.no2} icon={Wind} />
            <MetricRow label="CO" metric={airQuality.co} icon={Wind} />
            <MetricRow label="O₃ (Ozone)" metric={airQuality.o3} icon={Wind} />
            <MetricRow label="SO₂" metric={airQuality.so2} icon={Wind} />
          </div>
          <CardProvenanceFooter metrics={airQuality} />
        </CardContent>
      </Card>
    </div>
  )
}

export default LocationMonitoringCards
