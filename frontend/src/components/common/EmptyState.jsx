import { Inbox } from 'lucide-react'
import { cn } from '@/utils/cn'

export function EmptyState({
  icon: Icon = Inbox,
  title = 'No data available',
  description,
  action,
  className,
}) {
  return (
    <div
      className={cn('flex flex-col items-center justify-center gap-3 text-center py-12', className)}
    >
      <div className="flex items-center justify-center w-12 h-12 rounded-full border border-border-soft bg-surface-2 text-muted">
        <Icon className="w-5 h-5" />
      </div>
      <h3 className="text-sm font-semibold text-mist">{title}</h3>
      {description && <p className="text-xs text-muted max-w-xs">{description}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  )
}

export default EmptyState
