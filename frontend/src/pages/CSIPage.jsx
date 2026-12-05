import { AlertCircle } from 'lucide-react'
import { SectionTitle } from '@/components/common/SectionTitle'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/common/Card'
import { LocationBar } from '@/components/common/LocationBar'
import { SkeletonLoader, StaleDataBanner } from '@/components/common/SkeletonLoader'
import { ErrorState } from '@/components/common/ErrorState'
import { EmptyState } from '@/components/common/EmptyState'
import { CompoundStressCard } from '@/components/dashboard/CompoundStressCard'
import { useMonitoringContext } from '@/hooks/monitoringContext'

export function CSIPage() {
  const { monitoring, loading, error, isStale, refresh } = useMonitoringContext()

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
        subtitle="Feature 4 · Backend-calculated prototype index (CSI = 0.5 × Air Risk + 0.5 × Heat Risk)"
      />

      <LocationBar h3Index={monitoring?.h3_index} loading={loading} onRefresh={refresh} />

      {isStale && <StaleDataBanner timestamp={monitoring?.retrieved_at} />}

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
            <div className="flex items-start gap-2.5 rounded-lg border border-amber-soft bg-amber-soft px-4 py-3 text-xs text-amber">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <div>
                <p className="font-semibold">CSI not available</p>
                <p className="mt-0.5">
                  Missing required inputs: {missingInputs.join('; ') || 'Air or Heat component missing'}.
                </p>
              </div>
            </div>
          )}

          <div className="grid gap-6 lg:grid-cols-12">
            <div className="lg:col-span-5">
              <CompoundStressCard compoundStress={csi} className="h-full" />
            </div>

            <div className="lg:col-span-7 grid gap-6 sm:grid-cols-2">
              <Card padded borderGradient>
                <CardHeader className="mb-3">
                  <CardTitle>Air Pollution Risk Component</CardTitle>
                  <p className="text-xs text-muted">50% weight · CPCB NAAQS thresholds</p>
                </CardHeader>
                <CardContent className="space-y-3">
                  <div className="flex items-baseline gap-1">
                    <span className="text-2xl font-bold text-emerald-400">
                      {airAvailable ? Number(airRisk.overall_score).toFixed(1) : 'Not available'}
                    </span>
                    {airAvailable && <span className="text-xs text-muted">/ 100</span>}
                  </div>
                  {airAvailable ? (
                    <>
                      <p className="text-xs text-muted-soft">
                        Highest contributor:{' '}
                        <span className="text-mist font-medium">
                          {airRisk.highest_contributor || '—'}
                        </span>
                      </p>
                      <div className="space-y-1.5 border-t border-border-soft pt-2">
                        {Object.entries(airRisk.per_parameter || {}).map(([key, p]) => (
                          <div
                            key={key}
                            className="flex items-center justify-between text-xs text-muted-soft"
                          >
                            <span>
                              {p.parameter} ({Number(p.measured_value).toFixed(1)} {p.unit})
                            </span>
                            <span className="font-mono text-mist">
                              {Number(p.score_0_100).toFixed(1)}
                            </span>
                          </div>
                        ))}
                      </div>
                    </>
                  ) : (
                    <p className="text-xs text-amber">Air pollution inputs missing.</p>
                  )}
                </CardContent>
              </Card>

              <Card padded borderGradient>
                <CardHeader className="mb-3">
                  <CardTitle>Heat Stress Risk Component</CardTitle>
                  <p className="text-xs text-muted">50% weight · Documented threshold flags</p>
                </CardHeader>
                <CardContent className="space-y-3">
                  <div className="flex items-baseline gap-1">
                    <span className="text-2xl font-bold text-amber-400">
                      {heatAvailable ? Number(heatRisk.overall_score).toFixed(1) : 'Not available'}
                    </span>
                    {heatAvailable && <span className="text-xs text-muted">/ 100</span>}
                  </div>
                  {heatAvailable ? (
                    <>
                      <p className="text-xs text-muted-soft">
                        Valid parameters:{' '}
                        <span className="text-mist font-medium">
                          {heatRisk.valid_param_count} / 4
                        </span>
                      </p>
                      <div className="space-y-1.5 border-t border-border-soft pt-2">
                        {Object.entries(heatRisk.per_parameter || {}).map(([key, p]) => (
                          <div
                            key={key}
                            className="flex items-center justify-between text-xs text-muted-soft"
                          >
                            <span>{p.parameter}</span>
                            <span className="font-mono text-mist">
                              {Number(p.value).toFixed(1)} {p.unit} {p.stress_flag ? '⚠' : ''}
                            </span>
                          </div>
                        ))}
                      </div>
                    </>
                  ) : (
                    <p className="text-xs text-amber">Heat stress inputs missing.</p>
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
