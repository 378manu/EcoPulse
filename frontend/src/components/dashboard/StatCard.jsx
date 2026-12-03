import { Card } from '@/components/common/Card'
import { cn } from '@/utils/cn'

export function StatCard({
  title,
  value,
  unit,
  trend,
  trendLabel,
  icon: Icon,
  className,
  demo = true,
}) {
  const trendVariant = trend === 'up' ? 'text-emerald-soft' : trend === 'down' ? 'text-rose-soft' : 'text-muted-soft'

  return (
    <Card className={cn('group', className)} padded hover borderGradient>
      <div className="flex items-start justify-between gap-3">
        <div className="flex flex-col gap-1">
          <p className="text-xs text-muted font-medium uppercase tracking-wider">{title}</p>
          <div className="flex items-baseline gap-1">
            <span className="text-xl font-bold text-mist">{value}</span>
            {unit && <span className="text-xs text-muted">{unit}</span>}
          </div>
          {trend !== undefined && (
            <div className="flex items-center gap-1">
              <span className={`text-[10px] font-medium ${trendVariant}`}>
                {trend === 'up' ? '▲' : trend === 'down' ? '▼' : '–'} {trendLabel}
              </span>
            </div>
          )}
        </div>
        {Icon && (
          <div className="flex shrink-0 items-center justify-center w-9 h-9 rounded-lg border border-border-soft bg-surface-2 text-muted">
            <Icon className="w-4 h-4" />
          </div>
        )}
      </div>
      {demo && (
        <div className="mt-4 flex items-center gap-1.5">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-soft" />
          <span className="text-[10px] text-emerald-soft">Demo data</span>
        </div>
      )}
    </Card>
  )
}

export default StatCard
