import { useState, useEffect, useMemo } from 'react'
import { ShieldCheck, RefreshCw, AlertCircle, Sparkles } from 'lucide-react'
import { SectionTitle } from '@/components/common/SectionTitle'
import { Card } from '@/components/common/Card'
import { LocationBar } from '@/components/common/LocationBar'
import { SkeletonLoader, StaleDataBanner } from '@/components/common/SkeletonLoader'
import { ErrorState } from '@/components/common/ErrorState'
import { EmptyState } from '@/components/common/EmptyState'
import { RecommendationCard } from '@/components/dashboard/RecommendationCard'
import { useMonitoringContext } from '@/hooks/monitoringContext'
import { useProfileContext } from '@/hooks/profileContext'
import { evaluateGuidance, evaluateRecommendations } from '@/lib/monitoringService'

export function RecommendationsPage() {
  const {
    monitoring,
    loading: monitoringLoading,
    error: monitoringError,
    isStale,
    refresh: refreshMonitoring,
  } = useMonitoringContext()
  const { profile } = useProfileContext()

  const [evalState, setEvalState] = useState({ key: null, data: null, error: null })
  const [guidanceState, setGuidanceState] = useState({ key: null, data: null, error: null })
  const [retryTick, setRetryTick] = useState(0)

  const requestPayload = useMemo(() => {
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
  }, [monitoring])

  const activeKey = monitoring
    ? `${monitoring.latitude},${monitoring.longitude},${monitoring.retrieved_at}#${retryTick}`
    : null

  const guidanceKey =
    activeKey && profile?.id
      ? `${activeKey}:profile=${profile.id}:${profile.updated_at || ''}`
      : null

  useEffect(() => {
    if (!requestPayload || !activeKey) return
    const controller = new AbortController()
    let active = true
    evaluateRecommendations(requestPayload, { signal: controller.signal })
      .then((res) => {
        if (active) setEvalState({ key: activeKey, data: res, error: null })
      })
      .catch((err) => {
        if (!active || err?.name === 'CanceledError' || err?.name === 'AbortError') return
        setEvalState({
          key: activeKey,
          data: null,
          error:
            err?.response?.data?.detail ||
            err?.message ||
            'Unable to evaluate recommendations.',
        })
      })
    return () => {
      active = false
      controller.abort()
    }
  }, [requestPayload, activeKey])

  useEffect(() => {
    if (!requestPayload || !guidanceKey || !profile?.id) return
    const controller = new AbortController()
    let active = true
    evaluateGuidance({ ...requestPayload, profile_id: profile.id }, { signal: controller.signal })
      .then((res) => {
        if (active) setGuidanceState({ key: guidanceKey, data: res, error: null })
      })
      .catch((err) => {
        if (!active || err?.name === 'CanceledError' || err?.name === 'AbortError') return
        setGuidanceState({
          key: guidanceKey,
          data: null,
          error:
            err?.response?.data?.error ||
            err?.response?.data?.detail ||
            err?.message ||
            'Unable to load tailored guidance.',
        })
      })
    return () => {
      active = false
      controller.abort()
    }
  }, [requestPayload, guidanceKey, profile?.id])

  const evalLoading = Boolean(activeKey) && evalState.key !== activeKey
  const evalData = evalState.key === activeKey ? evalState.data : null
  const evalError = evalState.key === activeKey ? evalState.error : null

  const guidanceLoading = Boolean(guidanceKey) && guidanceState.key !== guidanceKey
  const guidanceData = guidanceKey && guidanceState.key === guidanceKey ? guidanceState.data : null
  const guidanceError = guidanceKey && guidanceState.key === guidanceKey ? guidanceState.error : null

  const loading = monitoringLoading || evalLoading
  const error = monitoringError || evalError
  const recommendations = evalData?.recommendations || []
  const missingParams = evalData?.missing_parameters || []

  return (
    <div className="space-y-6">
      <SectionTitle
        title="Smart Recommendation Engine"
        subtitle="Feature 7 · One coordinated rule-based action list from current conditions"
        action={
          <button
            type="button"
            onClick={() => setRetryTick((t) => t + 1)}
            disabled={loading || !monitoring}
            className="inline-flex items-center gap-1.5 rounded-lg border border-border-soft bg-surface-3 px-3 py-1.5 text-xs font-medium text-mist hover:bg-surface-2 transition-colors disabled:opacity-60"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            Re-evaluate Rules
          </button>
        }
      />

      <LocationBar h3Index={monitoring?.h3_index} loading={monitoringLoading} onRefresh={refreshMonitoring} />

      {isStale && <StaleDataBanner timestamp={monitoring?.retrieved_at} />}

      {profile?.id && !monitoringLoading && !monitoringError && requestPayload && (
        <section aria-labelledby="tailored-guidance-heading" className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2
              id="tailored-guidance-heading"
              className="flex items-center gap-2 text-sm font-semibold text-emerald-soft"
            >
              <Sparkles className="w-4 h-4" />
              Tailored for you
            </h2>
            {profile.nickname && (
              <span className="text-xs text-muted-soft">Preferences for {profile.nickname}</span>
            )}
          </div>

          <p className="text-xs text-amber rounded-lg border border-amber-soft/50 bg-surface-2 px-3 py-2">
            General environmental guidance based on current environmental conditions and your optional
            preferences. Not medical advice.
          </p>

          {guidanceLoading ? (
            <SkeletonLoader rows={2} />
          ) : guidanceError ? (
            <Card padded>
              <ErrorState
                title="Tailored guidance unavailable"
                description={guidanceError}
                onRetry={() => setRetryTick((t) => t + 1)}
              />
            </Card>
          ) : guidanceData?.guidance?.length > 0 ? (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {guidanceData.guidance.map((item) => (
                <RecommendationCard
                  key={`guidance-${item.rule_id}`}
                  recommendation={{
                    ...item,
                    action: item.message,
                  }}
                />
              ))}
            </div>
          ) : null}
        </section>
      )}

      {loading ? (
        <SkeletonLoader rows={3} />
      ) : error ? (
        <Card padded>
          <ErrorState
            title="Recommendations unavailable"
            description={error}
            onRetry={() => (monitoringError ? refreshMonitoring() : setRetryTick((t) => t + 1))}
          />
        </Card>
      ) : !monitoring || !evalData ? (
        <Card padded>
          <EmptyState
            icon={AlertCircle}
            title="Environmental data is unavailable"
            description="Recommendations cannot be evaluated until location conditions are loaded."
          />
        </Card>
      ) : recommendations.length === 0 ? (
        <Card padded>
          {missingParams.length === 0 ? (
            <EmptyState
              icon={ShieldCheck}
              title="No precautions needed for current conditions"
              description="All expected weather and air-quality parameters are present and below configured thresholds."
            />
          ) : (
            <EmptyState
              icon={AlertCircle}
              title="Environmental data is unavailable"
              description={`Missing inputs: ${missingParams.join(', ')}.`}
            />
          )}
        </Card>
      ) : (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-muted-soft">
            <span>
              Rule set version:{' '}
              <code className="font-mono text-mist">{evalData.config_version}</code>
            </span>
            <span>{evalData.disclaimer}</span>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {recommendations.map((rec) => (
              <RecommendationCard key={rec.rule_id} recommendation={rec} />
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

export default RecommendationsPage
