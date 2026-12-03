import { AlertCircle, RefreshCw } from 'lucide-react'
import { cn } from '@/utils/cn'

export function ErrorState({
  title = 'Something went wrong',
  description,
  onRetry,
  className,
}) {
  return (
    <div
      className={cn(
        'flex flex-col items-center justify-center gap-3 text-center py-12',
        className
      )}
      role="alert"
    >
      <div className="flex items-center justify-center w-12 h-12 rounded-full border border-border-soft bg-surface-2 text-rose-soft">
        <AlertCircle className="w-5 h-5" />
      </div>
      <h3 className="text-sm font-semibold text-mist">{title}</h3>
      {description && <p className="text-xs text-muted max-w-xs">{description}</p>}
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="inline-flex items-center gap-1.5 mt-4 rounded-lg border border-border-soft bg-surface-3 px-3 py-1.5 text-xs text-mist hover:bg-surface-2 transition-colors"
        >
          <RefreshCw className="w-3 h-3" />
          Try again
        </button>
      )}
    </div>
  )
}

export default ErrorState
