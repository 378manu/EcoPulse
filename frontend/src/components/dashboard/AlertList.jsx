import { Clock, MapPin } from 'lucide-react'
import { cn } from '@/utils/cn'

export function AlertItem({ alert, className }) {
  const severityVariant =
    alert.severity === 'moderate'
      ? 'border-amber-soft bg-amber-soft text-amber'
      : 'border-emerald-subtle text-emerald-soft bg-emerald-subtle'

  return (
    <div
      className={cn(
        'flex flex-col gap-1.5 px-3 py-2.5 rounded-lg border border-border-soft bg-surface-2 hover:bg-surface-3 transition-colors',
        className
      )}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-start gap-2">
          <MapPin className="w-3 h-3 shrink-0 text-muted-soft mt-0.5" />
          <div>
            <p className="text-xs font-medium text-mist truncate">{alert.title}</p>
            <p className="text-[10px] text-muted">{alert.location}</p>
          </div>
        </div>
        <span className={`text-[10px] font-medium ${severityVariant} uppercase tracking-wider whitespace-nowrap`}>
          {alert.severity}
        </span>
      </div>
      <div className="flex items-center gap-1.5 text-[10px] text-muted">
        <Clock className="w-3 h-3 shrink-0" />
        <span>{alert.time}</span>
        <span className="w-px h-3 bg-border-soft" />
        <span className="inline-flex items-center rounded-full border border-emerald-subtle px-1.5 py-0.5 text-emerald-soft bg-emerald-subtle">Demo</span>
      </div>
    </div>
  )
}

export function AlertList({ alerts, className, title = 'Recent environmental alerts', demo = true }) {
  return (
    <div className={cn(className)}>
      {title && (
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-semibold text-mist">{title}</h3>
          <span className="text-[10px] text-emerald-soft">{demo ? 'Demo data' : ''}</span>
        </div>
      )}
      <div className="space-y-2">
        {alerts.length ? (
          alerts.map((alert) => <AlertItem key={alert.id} alert={alert} />)
        ) : (
          <div className="px-3 py-3 text-center text-xs text-muted">No recent alerts</div>
        )}
      </div>
    </div>
  )
}

export default AlertList
