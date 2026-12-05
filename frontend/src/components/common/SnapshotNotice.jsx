import { Database, AlertCircle } from 'lucide-react'
import { formatUtcDate, formatUtcDateTime } from '@/lib/delhiLocations'
import { cn } from '@/utils/cn'

export function SnapshotBanner({ monitoring, isSnapshotMode, className }) {
  if (!isSnapshotMode) return null

  if (!monitoring) {
    return (
      <div
        role="status"
        data-testid="snapshot-banner"
        className={cn(
          'flex items-center gap-2 rounded-lg border border-risk-moderate bg-risk-moderate-tint px-4 py-2.5 text-xs font-medium text-text-primary',
          className
        )}
      >
        <Database className="w-4 h-4 shrink-0" />
        <span>Showing stored Delhi snapshot mode. Not live.</span>
      </div>
    )
  }

  const hasSnapshot = monitoring.has_snapshot !== false
  const collectedAt = monitoring?.snapshot_collected_at || monitoring?.retrieved_at || null

  if (!hasSnapshot) {
    return (
      <div
        role="status"
        data-testid="snapshot-banner"
        className={cn(
          'flex items-start gap-2.5 rounded-lg border border-risk-moderate bg-risk-moderate-tint px-4 py-3 text-xs text-text-primary',
          className
        )}
      >
        <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
        <div>
          <p className="font-semibold">No snapshot for this location</p>
          <p className="mt-0.5 text-text-secondary">
            Showing stored Delhi snapshot mode (Not live). Values show Not available until readings are collected.
          </p>
        </div>
      </div>
    )
  }

  return (
    <div
      role="status"
      data-testid="snapshot-banner"
      className={cn(
        'flex items-center gap-2 rounded-lg border border-risk-moderate bg-risk-moderate-tint px-4 py-2.5 text-xs font-medium text-text-primary',
        className
      )}
    >
      <Database className="w-4 h-4 shrink-0" />
      <span>
        Showing stored readings collected on {formatUtcDate(collectedAt)}. Not live.
      </span>
    </div>
  )
}

export function SnapshotBadge({
  collectedAt,
  hasSnapshot = true,
  isSnapshotMode = false,
  className,
}) {
  if (!isSnapshotMode) return null

  const text =
    !hasSnapshot || !collectedAt
      ? 'No snapshot for this location · Not available'
      : `Collected ${formatUtcDateTime(collectedAt)}, Open-Meteo, model estimate.`

  return (
    <span
      data-testid="snapshot-badge"
      className={cn(
        'inline-flex items-center gap-1 rounded-full border border-border-subtle bg-accent-light px-2.5 py-0.5 text-[11px] font-medium text-text-primary',
        className
      )}
    >
      <Database className="w-3 h-3 shrink-0" />
      <span>{text}</span>
    </span>
  )
}
