import { Wind, Sun, ThermometerSun, ShieldAlert, Info, CloudRain, Layers } from 'lucide-react'
import { cn } from '@/utils/cn'

const ICONS = {
  'Combined Stress': Layers,
  'Air Quality': Wind,
  'Heat & Climate': ThermometerSun,
  'UV Exposure': Sun,
  Weather: CloudRain,
  'Data Notice': Info,
  General: ShieldAlert,
}

const PRIORITY_STYLES = {
  high: 'border-rose-soft text-rose bg-rose-soft',
  moderate: 'border-amber-soft text-amber bg-amber-soft',
  low: 'border-emerald-subtle text-emerald-soft bg-emerald-subtle',
  info: 'border-border-soft text-muted-soft bg-surface-3',
}

export function RecommendationCard({ recommendation, className }) {
  const Icon = ICONS[recommendation.category] || Wind
  const bodyText = recommendation.action || recommendation.body || ''
  const priority = recommendation.priority || 'info'
  const priorityStyle = PRIORITY_STYLES[priority] || PRIORITY_STYLES.info

  return (
    <article
      className={cn(
        'group flex items-start gap-3 rounded-lg border border-border-soft bg-surface-2 p-4 hover:bg-surface-3 transition-colors',
        className
      )}
    >
      <div className="flex shrink-0 items-center justify-center w-9 h-9 rounded-lg border border-border-soft bg-surface-3 text-muted">
        <Icon className="w-4 h-4" />
      </div>
      <div className="flex-1 min-w-0 space-y-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h4 className="text-sm font-semibold text-mist">{recommendation.title}</h4>
          {recommendation.priority && (
            <span
              className={cn(
                'inline-flex items-center rounded-full border px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider',
                priorityStyle
              )}
            >
              {priority}
            </span>
          )}
        </div>

        <p className="text-xs text-muted leading-relaxed">{bodyText}</p>

        <div className="flex flex-wrap items-center gap-2 pt-1 text-[10px] text-muted-soft">
          <span className="font-semibold text-emerald-soft uppercase tracking-wider">
            {recommendation.category}
          </span>
          {recommendation.rule_id && (
            <span className="font-mono rounded border border-border-soft bg-surface-3 px-1.5 py-0.5 text-mist-soft">
              Rule: {recommendation.rule_id}
            </span>
          )}
          {recommendation.adjustment_label && (
            <span className="rounded border border-emerald-subtle bg-emerald-subtle px-1.5 py-0.5 text-emerald-soft font-medium">
              {recommendation.adjustment_label}
            </span>
          )}
        </div>

        {recommendation.threshold_triggered && (
          <p className="text-[11px] text-muted-soft">
            Trigger: <span className="text-mist-soft">{recommendation.threshold_triggered}</span>
          </p>
        )}
      </div>
    </article>
  )
}

export default RecommendationCard
