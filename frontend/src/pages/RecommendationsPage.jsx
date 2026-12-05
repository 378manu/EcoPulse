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
import {
  evaluatePersonalRecommendations,
  evaluateRecommendations,
} from '@/lib/monitoringService'

export function RecommendationsPage() {
  const {
    monitoring,
    loading: monitoringLoading,
    error: monitoringError,
    isStale,
    refresh: refreshMonitoring,
  } = useMonitoringContext()
  const { profileId } = useProfileContext()

  const [evalState, setEvalState] = useState({ key: null, data: null, error: null })
  const [personalState, setPersonalState] = useState({ key: null, data: null, error: null })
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

  const personalKey = activeKey && profileId ? `${activeKey}:profile=${profileId}` : null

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
    if (!requestPayload || !personalKey || !profileId) return
    const controller = new AbortController()
    let active = true
    evaluatePersonalRecommendations(
      { ...requestPayload, profile_id: profileId },
      { signal: controller.signal }
    )
      .then((res) => {
        if (active) setPersonalState({ key: personalKey, data: res, error: null })
      })
      .catch((err) => {
        if (!active || err?.name === 'CanceledError' || err?.name === 'AbortError') return
        setPersonalState({
          key: personalKey,
          data: null,
          error:
            err?.response?.data?.error ||
            err?.response?.data?.detail ||
            err?.message ||
            'Personal guidance unavailable.',
        })
      })
    return () => {
      active = false
      controller.abort()
    }
  }, [requestPayload, personalKey, profileId])

  const evalLoading = Boolean(activeKey) && evalState.key !== activeKey
  const evalData = evalState.key === activeKey ? evalState.data : null
  const evalError = evalState.key === activeKey ? evalState.error : null

  const personalLoading = Boolean(personalKey) && personalState.key !== personalKey
  const personalData = personalKey && personalState.key === personalKey ? personalState.data : null
  const personalError = personalKey && personalState.key === personalKey ? personalState.error : null

  const loading = monitoringLoading || evalLoading
  const error = monitoringError || evalError
  const recommendations = evalData?.recommendations || []
  const missingParams = evalData?.missing_parameters || []
  const showPersonalSection = Boolean(profileId && !monitoringLoading && !monitoringError && requestPayload)

  const generalContent = loading ? (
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
        title="Data unavailable."
        description="Recommendations cannot be evaluated until location conditions are loaded."
      />
    </Card>
  ) : recommendations.length === 0 ? (
    <Card padded>
      {missingParams.length === 0 ? (
        <EmptyState
          icon={ShieldCheck}
          title="No precautions needed"
          description="All expected weather and air-quality parameters are present and below configured thresholds."
        />
      ) : (
        <EmptyState
          icon={AlertCircle}
          title="Data unavailable."
          description={`Missing inputs: ${missingParams.join(', ')}.`}
        />
      )}
    </Card>
  ) : (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-text-secondary">
        <span>
          Rule set version:{' '}
          <code className="font-mono font-medium text-text-primary">{evalData.config_version}</code>
        </span>
        <span>{evalData.disclaimer}</span>
      </div>

      <div
        className={
          showPersonalSection
            ? 'grid gap-4 sm:grid-cols-2'
            : 'grid gap-4 sm:grid-cols-2 lg:grid-cols-3'
        }
      >
        {recommendations.map((rec) => (
          <RecommendationCard key={rec.rule_id} recommendation={rec} />
        ))}
      </div>
    </div>
  )

  return (
    <div className="space-y-6">
      <SectionTitle
        title="General precautions"
        subtitle="Feature 7 · Fixed rule-based precautions derived strictly from current environmental data"
        action={
          <button
            type="button"
            onClick={() => setRetryTick((t) => t + 1)}
            disabled={loading || !monitoring}
            className="inline-flex items-center justify-center gap-1.5 min-h-[44px] rounded-lg border border-text-primary bg-transparent px-3.5 py-2 text-xs font-medium text-text-primary hover:bg-accent-light transition-colors disabled:opacity-60 cursor-pointer"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            Re-evaluate Rules
          </button>
        }
      />

      <LocationBar h3Index={monitoring?.h3_index} loading={monitoringLoading} onRefresh={refreshMonitoring} />

      {isStale && <StaleDataBanner timestamp={monitoring?.retrieved_at} />}

      {showPersonalSection ? (
        <div className="grid gap-6 lg:grid-cols-12 items-start">
          <div className="lg:col-span-7">{generalContent}</div>

          <section
            aria-labelledby="for-you-heading"
            className="lg:col-span-5 space-y-4 rounded-xl border border-border-subtle bg-surface p-5 shadow-card"
          >
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-accent-green" />
              <h2 id="for-you-heading" className="text-base font-semibold text-text-primary">
                For you
              </h2>
            </div>

            {personalLoading ? (
              <SkeletonLoader rows={2} />
            ) : personalError ? (
              <p className="text-xs font-medium text-text-primary rounded-lg border border-risk-moderate bg-risk-moderate-tint px-3 py-2">
                Personal guidance unavailable.
              </p>
            ) : personalData?.recommendations?.length > 0 ? (
              <div className="grid gap-4">
                {personalData.recommendations.map((item) => (
                  <RecommendationCard
                    key={`personal-${item.rule_id}`}
                    recommendation={{
                      ...item,
                      adjustment_label: item.adjustment_label || 'Adjusted from general guidance',
                    }}
                  />
                ))}
              </div>
            ) : null}

            <p className="text-xs text-text-secondary">
              General guidance based on environmental conditions and your optional preferences. Not
              medical advice.
            </p>
          </section>
        </div>
      ) : (
        generalContent
      )}
    </div>
  )
}

export default RecommendationsPage
