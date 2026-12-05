import { Loader } from 'lucide-react'
import { cn } from '@/utils/cn'

export function LoadingState({ className, message = 'Loading…', small = false }) {
  return (
    <div
      className={cn(
        'inline-flex items-center gap-2 rounded-full border border-border-subtle bg-surface px-3 py-1 text-text-secondary text-xs',
        small && 'px-2 py-0.5',
        className
      )}
      role="status"
      aria-label={message}
    >
      <Loader className="w-3 h-3 animate-spin" />
      <span>{message}</span>
    </div>
  )
}

export default LoadingState
