import { useState, useCallback } from 'react'
import { Sparkles, AlertCircle, CheckCircle2 } from 'lucide-react'
import { SectionTitle } from '@/components/common/SectionTitle'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/common/Card'
import { LocationBar } from '@/components/common/LocationBar'
import { SkeletonLoader, StaleDataBanner } from '@/components/common/SkeletonLoader'
import { SnapshotBanner, SnapshotBadge } from '@/components/common/SnapshotNotice'
import { ErrorState } from '@/components/common/ErrorState'
import { EmptyState } from '@/components/common/EmptyState'
import { useLocationContext } from '@/hooks/locationContext'
import { useMonitoringContext } from '@/hooks/monitoringContext'
import { explainEnvironmentalRisk } from '@/lib/monitoringService'

export function ExplanationPage() {
  const { dataSourceMode = 'live' } = useLocationContext()
  const { monitoring, loading: monitoringLoading, error: monitoringError, isStale, refresh } =
    useMonitoringContext()
  const isSnapshot = dataSourceMode === 'snapshot'
  const hasSnapshot = monitoring ? monitoring.has_snapshot !== false : true
  const snapshotCollectedAt = monitoring?.snapshot_collected_at || monitoring?.retrieved_at || null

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
        title="AI-Powered Environmental Insights"
        subtitle="Short plain-language summary of current environmental conditions"
      />

      <LocationBar h3Index={monitoring?.h3_index} loading={monitoringLoading} onRefresh={refresh} />

      <SnapshotBanner monitoring={monitoring} isSnapshotMode={isSnapshot} />

      {!isSnapshot && isStale && <StaleDataBanner timestamp={monitoring?.retrieved_at} />}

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
              <CardTitle className="flex items-center gap-2 text-base">
                <Sparkles className="w-4 h-4 text-accent-green" />
                Plain-Language Explanation
              </CardTitle>
              <p className="text-xs text-text-secondary">
                Brief summary of current air and heat conditions.
              </p>
              {isSnapshot && (
                <SnapshotBadge
                  collectedAt={snapshotCollectedAt}
                  hasSnapshot={hasSnapshot}
                  isSnapshotMode={true}
                  className="mt-2"
                />
              )}
            </div>
            <button
              type="button"
              onClick={handleRequestExplanation}
              disabled={explainLoading || (isSnapshot && !hasSnapshot)}
              className="inline-flex items-center justify-center gap-1.5 min-h-[44px] rounded-lg bg-accent-green px-4 py-2 text-xs font-semibold text-on-accent hover:opacity-90 transition-opacity disabled:opacity-60 cursor-pointer"
            >
              <Sparkles className="w-3.5 h-3.5" />
              {explainLoading ? 'Generating…' : 'Explain Current Conditions'}
            </button>
          </CardHeader>

          <CardContent className="space-y-4">
            {explainLoading ? (
              <SkeletonLoader rows={1} />
            ) : explainError ? (
              <div className="rounded-lg border border-risk-very-high/30 bg-risk-very-high-tint p-4 space-y-2 text-xs text-risk-very-high">
                <div className="flex items-center gap-2 font-semibold">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>Explanation unavailable.</span>
                </div>
                <p>{explainError}</p>
              </div>
            ) : explainResult ? (
              explainResult.ai_available && explainResult.explanation ? (
                <div className="space-y-3 rounded-lg border border-border-subtle bg-background p-4">
                  <div className="flex items-center justify-between gap-2 text-[11px] text-text-primary">
                    <span className="inline-flex items-center gap-1.5 font-semibold">
                      <CheckCircle2 className="w-3.5 h-3.5 text-accent-green" />
                      Summary
                    </span>
                    <span className="font-mono text-text-secondary">{explainResult.model}</span>
                  </div>
                  <p className="text-sm text-text-primary leading-relaxed whitespace-pre-line">
                    {explainResult.explanation
                      .replace(/\s*This explanation is generated from EcoPulse data\. It is not medical advice\.\s*/gi, '')
                      .trim()}
                  </p>
                </div>
              ) : (
                <div className="rounded-lg border border-risk-moderate bg-risk-moderate-tint p-4 space-y-2 text-xs text-text-primary">
                  <div className="flex items-center gap-2 font-semibold">
                    <AlertCircle className="w-4 h-4 shrink-0" />
                    <span>
                      {explainResult.error_category || explainResult.rejected_reason
                        ? `Explanation unavailable: ${explainResult.error_category || explainResult.rejected_reason}.`
                        : 'Explanation unavailable.'}
                    </span>
                  </div>
                  <p className="text-text-secondary">{explainResult.message}</p>
                </div>
              )
            ) : (
              <EmptyState
                icon={Sparkles}
                title="Ready to explain current conditions"
                description='Click "Explain Current Conditions" for a short summary.'
              />
            )}

            {/* Structured backend values always shown alongside */}
            <div className="rounded-lg border border-border-subtle bg-background p-4 space-y-2">
              <p className="text-xs font-semibold text-text-primary">
                Current Readings Summary
              </p>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                <div>
                  <span className="block text-[11px] text-text-secondary">Air Risk</span>
                  <span className="font-semibold text-text-primary">
                    {airScore != null ? `${Number(airScore).toFixed(1)} / 100` : 'Not available'}
                  </span>
                </div>
                <div>
                  <span className="block text-[11px] text-text-secondary">Heat Risk</span>
                  <span className="font-semibold text-text-primary">
                    {heatScore != null ? `${Number(heatScore).toFixed(1)} / 100` : 'Not available'}
                  </span>
                </div>
                <div>
                  <span className="block text-[11px] text-text-secondary">CSI (Prototype)</span>
                  <span className="font-semibold text-text-primary">
                    {csiScore != null ? `${Number(csiScore).toFixed(1)} / 100` : 'Not available'}
                  </span>
                </div>
                <div>
                  <span className="block text-[11px] text-text-secondary">Temperature</span>
                  <span className="font-semibold text-text-primary">
                    {monitoring.weather?.temperature?.value != null
                      ? `${Number(monitoring.weather.temperature.value).toFixed(1)} °C`
                      : 'Not available'}
                  </span>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}

export default ExplanationPage
