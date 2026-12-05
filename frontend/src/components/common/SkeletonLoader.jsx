import { Clock } from 'lucide-react'
import { Card } from '@/components/common/Card'
import { cn } from '@/utils/cn'

export function SkeletonLoader({ rows = 3, className }) {
  return (
    <div className={cn('space-y-4', className)} role="status" aria-label="Loading content">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {Array.from({ length: rows }).map((_, i) => (
          <Card key={i} padded>
            <div className="animate-pulse space-y-3">
              <div className="h-3 w-1/2 rounded bg-accent-light/60" />
              <div className="h-7 w-1/3 rounded bg-accent-light/60" />
              <div className="h-2.5 w-2/3 rounded bg-accent-light/60" />
            </div>
          </Card>
        ))}
      </div>
    </div>
  )
}

export function StaleDataBanner({ timestamp, className }) {
  return (
    <div
      className={cn(
        'flex items-center gap-2 rounded-lg border border-risk-moderate bg-risk-moderate-tint px-3.5 py-2.5 text-xs font-medium text-text-primary',
        className
      )}
      role="status"
    >
      <Clock className="w-4 h-4 shrink-0" />
      <span>
        Data may be stale (older than 2 hours{timestamp ? ` · last updated ${new Date(timestamp).toLocaleString()}` : ''}).
        Click Refresh to fetch latest observations.
      </span>
    </div>
  )
}

export default SkeletonLoader
