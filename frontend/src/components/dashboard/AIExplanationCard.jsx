import { useState, useEffect } from 'react'
import { Sparkles, RefreshCw, AlertCircle, CheckCircle2 } from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/common/Card'
import { LoadingState } from '@/components/common/LoadingState'
import { explainEnvironmentalRisk } from '@/lib/monitoringService'

export function AIExplanationCard({ monitoring }) {
  const [state, setState] = useState({ key: null, result: null, error: null })
  const [refreshTick, setRefreshTick] = useState(0)

  const activeKey = monitoring
    ? `${monitoring.latitude},${monitoring.longitude},${monitoring.retrieved_at}#${refreshTick}`
    : null

  const loading = Boolean(activeKey) && state.key !== activeKey
  const result = state.key === activeKey ? state.result : null
  const error = state.key === activeKey ? state.error : null

  useEffect(() => {
    if (!monitoring || !activeKey) return
    const controller = new AbortController()
    let active = true
    explainEnvironmentalRisk(monitoring, { signal: controller.signal })
      .then((res) => {
        if (active) setState({ key: activeKey, result: res, error: null })
      })
      .catch((err) => {
        if (!active || err?.name === 'CanceledError' || err?.name === 'AbortError') return
        setState({
          key: activeKey,
          result: null,
          error: err?.response?.data?.detail || err?.message || 'Explanation request failed.',
        })
      })
    return () => {
      active = false
      controller.abort()
    }
  }, [monitoring, activeKey])

  if (!monitoring) return null

  const airScore = monitoring.risk?.air_pollution_risk?.overall_score
  const heatScore = monitoring.risk?.heat_stress_risk?.overall_score
  const csiScore = monitoring.risk?.compound_stress?.csi

  return (
    <Card padded borderGradient>
      <CardHeader className="mb-3 flex items-start justify-between gap-2">
        <div>
          <CardTitle className="flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-emerald-soft" />
            AI Plain-Language Risk Summary
          </CardTitle>
          <p className="text-xs text-muted">
            Generated strictly from backend-computed numbers; validated against hallucinations
          </p>
        </div>
        <button
          type="button"
          onClick={() => setRefreshTick((t) => t + 1)}
          disabled={loading}
          className="inline-flex items-center gap-1 rounded-lg border border-border-soft bg-surface-3 px-2.5 py-1 text-[11px] text-mist hover:bg-surface-2 transition-colors disabled:opacity-60"
        >
          <RefreshCw className={`w-3 h-3 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </CardHeader>

      <CardContent className="space-y-3">
        {loading ? (
          <div className="py-3">
            <LoadingState message="Generating validated AI explanation…" />
          </div>
        ) : error ? (
          <div className="rounded-lg border border-rose-soft bg-rose-soft p-3 text-xs text-rose flex items-start gap-2">
            <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
            <div>
              <p className="font-medium">AI explanation unavailable: {error}</p>
              <p className="mt-1 text-mist-soft">
                Backend structured scores — Air Risk:{' '}
                {airScore != null ? Number(airScore).toFixed(1) : 'Not available'} · Heat Risk:{' '}
                {heatScore != null ? Number(heatScore).toFixed(1) : 'Not available'} · CSI:{' '}
                {csiScore != null ? Number(csiScore).toFixed(1) : 'Not available'}
              </p>
            </div>
          </div>
        ) : result?.ai_available && result?.explanation ? (
          <div className="space-y-2.5">
            <div className="flex items-center gap-1.5 text-[11px] text-emerald-soft">
              <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
              <span>Numeric &amp; safety validation passed ({result.model || 'Gemini'})</span>
            </div>
            <p className="text-sm text-mist leading-relaxed whitespace-pre-line">
              {result.explanation}
            </p>
          </div>
        ) : (
          <div className="space-y-2 rounded-lg border border-amber-soft bg-amber-soft p-3 text-xs text-amber">
            <div className="flex items-start gap-2">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>
                {result?.message ||
                  'AI explanation is currently unavailable. Review the structured environmental data below.'}
              </span>
            </div>
            <div className="grid grid-cols-3 gap-2 pt-2 border-t border-border-soft text-[11px] text-mist-soft">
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
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  )
}

export default AIExplanationCard
