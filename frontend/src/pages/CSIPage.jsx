import { AlertCircle } from 'lucide-react'
import { SectionTitle } from '@/components/common/SectionTitle'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/common/Card'
import { LocationBar } from '@/components/common/LocationBar'
import { SkeletonLoader, StaleDataBanner } from '@/components/common/SkeletonLoader'
import { SnapshotBanner, SnapshotBadge } from '@/components/common/SnapshotNotice'
import { ErrorState } from '@/components/common/ErrorState'
import { EmptyState } from '@/components/common/EmptyState'
import { CompoundStressCard } from '@/components/dashboard/CompoundStressCard'
import { useLocationContext } from '@/hooks/locationContext'
import { useMonitoringContext } from '@/hooks/monitoringContext'
import { riskBadgeClasses, scoreLabel } from '@/lib/riskService'
import { cn } from '@/utils/cn'

const PARAM_LABELS = {
  pm25: 'PM2.5',
  'pm2.5': 'PM2.5',
  pm10: 'PM10',
  no2: 'NO₂',
  co: 'CO',
  o3: 'O₃',
  so2: 'SO₂',
  temperature: 'Temperature',
  apparent_temperature: 'Feels Like',
  relative_humidity: 'Humidity',
  wind_speed: 'Wind Speed',
}

function formatParamLabel(name) {
  if (!name) return '—'
  return PARAM_LABELS[String(name).toLowerCase()] || name
}

export function CSIPage() {
  const { dataSourceMode = 'live' } = useLocationContext()
  const { monitoring, loading, error, isStale, refresh } = useMonitoringContext()
  const isSnapshot = dataSourceMode === 'snapshot'
  const hasSnapshot = monitoring ? monitoring.has_snapshot !== false : true
  const snapshotCollectedAt = monitoring?.snapshot_collected_at || monitoring?.retrieved_at || null

  const airRisk = monitoring?.risk?.air_pollution_risk || null
  const heatRisk = monitoring?.risk?.heat_stress_risk || null
  const csi = monitoring?.risk?.compound_stress || null

  const airAvailable = airRisk && airRisk.overall_score != null
  const heatAvailable = heatRisk && heatRisk.overall_score != null
  const csiAvailable = Boolean(csi?.valid && csi?.csi != null)

  const missingInputs = []
  if (!airAvailable) missingInputs.push('Air Pollution Risk (no valid pollutant readings)')
  if (!heatAvailable) {
    const missingHeat = heatRisk?.missing_params?.length
      ? `missing: ${heatRisk.missing_params.join(', ')}`
      : 'fewer than 3 valid heat parameters'
    missingInputs.push(`Heat Stress Risk (${missingHeat})`)
  }

  return (
    <div className="space-y-6">
      <SectionTitle
        title="Combined Stress Index (CSI — Prototype)"
        subtitle="Prototype index combining air risk and heat risk (50% each)"
      />

      <LocationBar h3Index={monitoring?.h3_index} loading={loading} onRefresh={refresh} />

      <SnapshotBanner monitoring={monitoring} isSnapshotMode={isSnapshot} />

      {!isSnapshot && isStale && <StaleDataBanner timestamp={monitoring?.retrieved_at} />}

      {loading ? (
        <SkeletonLoader rows={3} />
      ) : error ? (
        <Card padded>
          <ErrorState title="CSI data unavailable" description={error} onRetry={refresh} />
        </Card>
      ) : !monitoring ? (
        <Card padded>
          <EmptyState
            title="CSI not available"
            description="No environmental observations loaded for this location."
          />
        </Card>
      ) : (
        <>
          {!csiAvailable && (
            <div className="flex items-start gap-2.5 rounded-lg border border-risk-moderate bg-risk-moderate-tint px-4 py-3 text-xs text-text-primary">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <div>
                <p className="font-semibold">CSI not available</p>
                <p className="mt-0.5 text-text-secondary">
                  Missing required inputs: {missingInputs.join('; ') || 'Air or Heat component missing'}.
                </p>
              </div>
            </div>
          )}

          <div className="grid gap-6 lg:grid-cols-12">
            <div className="lg:col-span-5 space-y-2">
              {isSnapshot && (
                <SnapshotBadge
                  collectedAt={snapshotCollectedAt}
                  hasSnapshot={hasSnapshot}
                  isSnapshotMode={true}
                />
              )}
              <CompoundStressCard compoundStress={csi} className="h-full" />
            </div>

            <div className="lg:col-span-7 grid gap-6 sm:grid-cols-2">
              <Card padded borderGradient>
                <CardHeader className="mb-3">
                  <div className="flex items-center justify-between gap-2">
                    <CardTitle>Air Pollution Risk Component</CardTitle>
                    {airAvailable && (
                      <span
                        className={cn(
                          'inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-semibold',
                          riskBadgeClasses(airRisk.overall_score)
                        )}
                      >
                        {scoreLabel(airRisk.overall_score)}
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-text-secondary">
                    0–100 score · Higher values mean higher air pollution stress
                  </p>
                  {isSnapshot && (
                    <SnapshotBadge
                      collectedAt={snapshotCollectedAt}
                      hasSnapshot={hasSnapshot}
                      isSnapshotMode={true}
                      className="mt-2"
                    />
                  )}
                </CardHeader>
                <CardContent className="space-y-3">
                  <div className="flex items-baseline gap-1">
                    <span className="text-2xl font-bold text-text-primary">
                      {airAvailable ? Number(airRisk.overall_score).toFixed(1) : 'Not available'}
                    </span>
                    {airAvailable && <span className="text-xs text-text-secondary">/ 100</span>}
                  </div>
                  {airAvailable ? (
                    <>
                      <p className="text-xs text-text-secondary">
                        Main contributor:{' '}
                        <span className="text-text-primary font-medium">
                          {formatParamLabel(airRisk.highest_contributor)}
                        </span>{' '}
                        · Driven by the highest pollutant sub-score.
                      </p>
                      <div className="space-y-2 border-t border-border-subtle pt-2.5">
                        {Object.entries(airRisk.per_parameter || {}).map(([key, p]) => (
                          <div
                            key={key}
                            className="flex items-center justify-between gap-2 text-xs text-text-secondary"
                          >
                            <span>
                              <strong className="font-medium text-text-primary">
                                {formatParamLabel(p.parameter)}
                              </strong>{' '}
                              ({Number(p.measured_value).toFixed(1)} {p.unit})
                            </span>
                            <span className="font-mono font-medium text-text-primary">
                              {Number(p.score_0_100).toFixed(1)} / 100
                            </span>
                          </div>
                        ))}
                      </div>
                    </>
                  ) : (
                    <p className="text-xs font-medium text-text-primary">Air pollution inputs missing.</p>
                  )}
                </CardContent>
              </Card>

              <Card padded borderGradient>
                <CardHeader className="mb-3">
                  <div className="flex items-center justify-between gap-2">
                    <CardTitle>Heat Stress Risk Component</CardTitle>
                    {heatAvailable && (
                      <span
                        className={cn(
                          'inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-semibold',
                          riskBadgeClasses(heatRisk.overall_score)
                        )}
                      >
                        {scoreLabel(heatRisk.overall_score)}
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-text-secondary">
                    0–100 score · Based on heat, humidity, and wind thresholds
                  </p>
                  {isSnapshot && (
                    <SnapshotBadge
                      collectedAt={snapshotCollectedAt}
                      hasSnapshot={hasSnapshot}
                      isSnapshotMode={true}
                      className="mt-2"
                    />
                  )}
                </CardHeader>
                <CardContent className="space-y-3">
                  <div className="flex items-baseline gap-1">
                    <span className="text-2xl font-bold text-text-primary">
                      {heatAvailable ? Number(heatRisk.overall_score).toFixed(1) : 'Not available'}
                    </span>
                    {heatAvailable && <span className="text-xs text-text-secondary">/ 100</span>}
                  </div>
                  {heatAvailable ? (
                    <>
                      <p className="text-xs text-text-secondary">
                        Checked{' '}
                        <span className="text-text-primary font-medium">
                          {heatRisk.valid_param_count} of 4
                        </span>{' '}
                        comfort conditions (temp &gt; 35 °C, feels-like &gt; 35 °C, humidity &gt; 80%).
                      </p>
                      <div className="space-y-2 border-t border-border-subtle pt-2.5">
                        {Object.entries(heatRisk.per_parameter || {}).map(([key, p]) => (
                          <div
                            key={key}
                            className="flex items-center justify-between gap-2 text-xs text-text-secondary"
                          >
                            <span className="font-medium text-text-primary">
                              {formatParamLabel(p.parameter)}
                            </span>
                            <div className="flex items-center gap-2">
                              <span className="font-mono font-medium text-text-primary">
                                {Number(p.value).toFixed(1)} {p.unit}
                              </span>
                              <span className="rounded-full border border-border-subtle bg-accent-light px-2 py-0.5 text-[10px] font-medium text-text-primary">
                                {p.stress_flag ? 'Above limit' : 'Normal'}
                              </span>
                            </div>
                          </div>
                        ))}
                      </div>
                    </>
                  ) : (
                    <p className="text-xs font-medium text-text-primary">Heat stress inputs missing.</p>
                  )}
                </CardContent>
              </Card>
            </div>
          </div>
        </>
      )}
    </div>
  )
}

export default CSIPage
