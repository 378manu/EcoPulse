import { useState, useCallback } from 'react'
import { Sparkles, AlertCircle, CheckCircle2 } from 'lucide-react'
import { SectionTitle } from '@/components/common/SectionTitle'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/common/Card'
import { LocationBar } from '@/components/common/LocationBar'
import { SkeletonLoader, StaleDataBanner } from '@/components/common/SkeletonLoader'
import { ErrorState } from '@/components/common/ErrorState'
import { EmptyState } from '@/components/common/EmptyState'
import { useMonitoringContext } from '@/hooks/monitoringContext'
import { explainEnvironmentalRisk } from '@/lib/monitoringService'

export function ExplanationPage() {
  const { monitoring, loading: monitoringLoading, error: monitoringError, isStale, refresh } =
    useMonitoringContext()

  const [explainState, setExplainState] = useState({
    key: null,
    loading: false,
    result: null,
    error: null,
  })

  const activeKey = monitoring
    ? `${monitoring.latitude},${monitoring.longitude},${monitoring.retrieved_at}`
    : null

  const handleRequestExplanation = useCallback(async () => {
    if (!monitoring || !activeKey) return
    setExplainState({ key: activeKey, loading: true, result: null, error: null })
    try {
      const res = await explainEnvironmentalRisk(monitoring)
      setExplainState({ key: activeKey, loading: false, result: res, error: null })
    } catch (err) {
      setExplainState({
        key: activeKey,
        loading: false,
        result: null,
        error: err?.response?.data?.detail || err?.message || 'Explanation unavailable.',
      })
    }
  }, [monitoring, activeKey])

  const isCurrent = explainState.key === activeKey
  const explainLoading = isCurrent && explainState.loading
  const explainResult = isCurrent ? explainState.result : null
  const explainError = isCurrent ? explainState.error : null

  const airScore = monitoring?.risk?.air_pollution_risk?.overall_score
  const heatScore = monitoring?.risk?.heat_stress_risk?.overall_score
  const csiScore = monitoring?.risk?.compound_stress?.csi

  return (
    <div className="space-y-6">
      <SectionTitle
        title="AI Environmental Risk Explanation"
        subtitle="Feature 5 · Plain-language explanation strictly validated against backend values"
      />

      <LocationBar h3Index={monitoring?.h3_index} loading={monitoringLoading} onRefresh={refresh} />

      {isStale && <StaleDataBanner timestamp={monitoring?.retrieved_at} />}

      {monitoringLoading ? (
        <SkeletonLoader rows={2} />
      ) : monitoringError ? (
        <Card padded>
          <ErrorState
            title="Monitoring data unavailable"
            description={monitoringError}
            onRetry={refresh}
          />
        </Card>
      ) : !monitoring ? (
        <Card padded>
          <EmptyState
            title="No environmental conditions loaded"
            description="Select a location to load readings before requesting an explanation."
          />
        </Card>
      ) : (
        <Card padded borderGradient>
          <CardHeader className="mb-4 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
            <div>
              <CardTitle className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-emerald-soft" />
                Plain-Language Explanation
              </CardTitle>
              <p className="text-xs text-muted">
                Generated from EcoPulse data using only backend-verified numbers.
              </p>
            </div>
            <button
              type="button"
              onClick={handleRequestExplanation}
              disabled={explainLoading}
              className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-subtle bg-emerald-subtle px-3.5 py-2 text-xs font-medium text-emerald-soft hover:bg-surface-3 transition-colors disabled:opacity-60"
            >
              <Sparkles className="w-3.5 h-3.5" />
              {explainLoading ? 'Generating…' : 'Explain Current Conditions'}
            </button>
          </CardHeader>

          <CardContent className="space-y-4">
            {explainLoading ? (
              <SkeletonLoader rows={1} />
            ) : explainError ? (
              <div className="rounded-lg border border-rose-soft bg-rose-soft p-4 space-y-2 text-xs text-rose">
                <div className="flex items-center gap-2 font-semibold">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>Explanation unavailable.</span>
                </div>
                <p>{explainError}</p>
              </div>
            ) : explainResult ? (
              explainResult.ai_available && (explainResult.environmental_summary?.length > 0 || explainResult.explanation) ? (
                <div className="space-y-4 rounded-lg border border-emerald-subtle bg-surface-2 p-4">
                  <div className="flex items-center justify-between gap-2 text-[11px] text-emerald-soft">
                    <span className="inline-flex items-center gap-1.5 font-medium">
                      <CheckCircle2 className="w-3.5 h-3.5" />
                      Generated from EcoPulse data.
                    </span>
                    <span className="font-mono text-muted-soft">{explainResult.model}</span>
                  </div>

                  {explainResult.environmental_summary?.length > 0 || explainResult.recommendations?.length > 0 ? (
                    <div className="space-y-4">
                      {explainResult.environmental_summary?.length > 0 && (
                        <div className="space-y-2">
                          <h4 className="text-xs font-semibold uppercase tracking-wider text-emerald-soft">
                            Environmental Summary
                          </h4>
                          <ul className="space-y-2">
                            {explainResult.environmental_summary.map((item, idx) => (
                              <li
                                key={`summary-${idx}`}
                                className="flex items-start gap-2.5 text-sm text-mist leading-relaxed"
                              >
                                <span className="mt-2 h-1.5 w-1.5 rounded-full bg-emerald-soft shrink-0" />
                                <span>
                                  {item.statement}{' '}
                                  <span className="font-mono text-xs text-muted-soft">
                                    ({item.evidence})
                                  </span>
                                </span>
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {explainResult.recommendations?.length > 0 && (
                        <div className="space-y-2 border-t border-border-soft pt-3">
                          <h4 className="text-xs font-semibold uppercase tracking-wider text-mist">
                            Recommendations
                          </h4>
                          <ul className="space-y-2">
                            {explainResult.recommendations.map((item, idx) => (
                              <li
                                key={`rec-${idx}`}
                                className="flex items-start gap-2.5 text-sm text-mist leading-relaxed"
                              >
                                <span className="mt-2 h-1.5 w-1.5 rounded-full bg-amber shrink-0" />
                                <span>
                                  {item.statement}{' '}
                                  <span className="font-mono text-xs text-muted-soft">
                                    ({item.evidence})
                                  </span>
                                </span>
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>
                  ) : (
                    <p className="text-sm text-mist leading-relaxed whitespace-pre-line">
                      {explainResult.explanation
                        .replace(/\s*This explanation is generated from EcoPulse data\. It is not medical advice\.\s*$/, '')
                        .trim()}
                    </p>
                  )}
                </div>
              ) : (
                <div className="rounded-lg border border-amber-soft bg-amber-soft p-4 space-y-2 text-xs text-amber">
                  <div className="flex items-center gap-2 font-semibold">
                    <AlertCircle className="w-4 h-4 shrink-0" />
                    <span>
                      {explainResult.error_category || explainResult.rejected_reason
                        ? `Explanation unavailable: ${explainResult.error_category || explainResult.rejected_reason}.`
                        : 'Explanation unavailable.'}
                    </span>
                  </div>
                  <p>{explainResult.message}</p>
                </div>
              )
            ) : (
              <EmptyState
                icon={Sparkles}
                title="Ready to explain current conditions"
                description='Click "Explain Current Conditions" to request a validated summary from the backend.'
              />
            )}

            {/* Structured backend values always shown alongside */}
            <div className="rounded-lg border border-border-soft bg-surface-2 p-4 space-y-2">
              <p className="text-xs font-semibold text-mist">
                Structured Backend Values ({monitoring.h3_index})
              </p>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                <div>
                  <span className="block text-[10px] text-muted-soft">Air Risk</span>
                  <span className="font-semibold text-mist">
                    {airScore != null ? `${Number(airScore).toFixed(1)} / 100` : 'Not available'}
                  </span>
                </div>
                <div>
                  <span className="block text-[10px] text-muted-soft">Heat Risk</span>
                  <span className="font-semibold text-mist">
                    {heatScore != null ? `${Number(heatScore).toFixed(1)} / 100` : 'Not available'}
                  </span>
                </div>
                <div>
                  <span className="block text-[10px] text-muted-soft">CSI (Prototype)</span>
                  <span className="font-semibold text-mist">
                    {csiScore != null ? `${Number(csiScore).toFixed(1)} / 100` : 'Not available'}
                  </span>
                </div>
                <div>
                  <span className="block text-[10px] text-muted-soft">Temperature</span>
                  <span className="font-semibold text-mist">
                    {monitoring.weather?.temperature?.value != null
                      ? `${Number(monitoring.weather.temperature.value).toFixed(1)} °C`
                      : 'Not available'}
                  </span>
                </div>
              </div>
            </div>

            <p className="text-[11px] text-muted-soft italic border-t border-border-soft pt-3">
              This explanation is generated from EcoPulse data. It is not medical advice.
            </p>
          </CardContent>
        </Card>
      )}
    </div>
  )
}

export default ExplanationPage
