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
  high: 'border-risk-very-high text-risk-very-high-text bg-risk-very-high',
  moderate: 'border-border-muted text-risk-moderate-text bg-risk-moderate',
  low: 'border-border-subtle text-risk-low-text bg-risk-low',
  info: 'border-border-muted text-text-primary bg-background',
}

export function RecommendationCard({ recommendation, className }) {
  const Icon = ICONS[recommendation.category] || Wind
  const bodyText = recommendation.action || recommendation.body || ''
  const priority = recommendation.priority || 'info'
  const priorityStyle = PRIORITY_STYLES[priority] || PRIORITY_STYLES.info

  return (
    <article
      className={cn(
        'group flex items-start gap-3 rounded-xl border border-border-subtle bg-surface p-4 shadow-card hover:bg-surface-elevated transition-colors',
        className
      )}
    >
      <div className="flex shrink-0 items-center justify-center w-9 h-9 rounded-lg border border-border-subtle bg-accent-light text-text-primary">
        <Icon className="w-4 h-4" />
      </div>
      <div className="flex-1 min-w-0 space-y-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h4 className="text-sm font-semibold text-text-primary">{recommendation.title}</h4>
          {recommendation.priority && (
            <span
              className={cn(
                'inline-flex items-center rounded-full border px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider',
                priorityStyle
              )}
            >
              {priority}
            </span>
          )}
        </div>

        <p className="text-xs text-text-secondary leading-relaxed">{bodyText}</p>

        <div className="flex flex-wrap items-center gap-2 pt-1 text-[11px] text-text-secondary">
          <span className="font-semibold text-text-primary uppercase tracking-wider">
            {recommendation.category}
          </span>
          {recommendation.rule_id && (
            <span className="font-mono rounded border border-border-muted bg-background px-1.5 py-0.5 text-text-primary">
              Rule: {recommendation.rule_id}
            </span>
          )}
          {recommendation.adjustment_label && (
            <span className="rounded border border-border-subtle bg-accent-light px-2 py-0.5 text-text-primary font-medium">
              {recommendation.adjustment_label}
            </span>
          )}
        </div>

        {recommendation.threshold_triggered && (
          <p className="text-[11px] text-text-secondary">
            Trigger: <span className="text-text-primary font-medium">{recommendation.threshold_triggered}</span>
          </p>
        )}
      </div>
    </article>
  )
}

export default RecommendationCard
