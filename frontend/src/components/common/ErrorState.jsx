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
      <div className="flex items-center justify-center w-12 h-12 rounded-full border border-risk-very-high/30 bg-risk-very-high-tint text-risk-very-high">
        <AlertCircle className="w-5 h-5" />
      </div>
      <h3 className="text-sm font-semibold text-text-primary">{title}</h3>
      {description && <p className="text-xs text-text-secondary max-w-xs">{description}</p>}
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="inline-flex items-center justify-center gap-1.5 mt-4 min-h-[44px] rounded-lg border border-text-primary bg-transparent px-4 py-2 text-xs font-medium text-text-primary hover:bg-accent-light transition-colors cursor-pointer"
        >
          <RefreshCw className="w-3 h-3" />
          Try again
        </button>
      )}
    </div>
  )
}

export default ErrorState
