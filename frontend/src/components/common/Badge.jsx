import { cn } from '@/utils/cn'

export function Badge({
  variant = 'default',
  size = 'md',
  className,
  children,
  ...props
}) {
  const variants = {
    default: 'border-border bg-surface-3 text-mist-soft',
    emerald: 'border-emerald-subtle bg-emerald-subtle text-emerald-soft',
    amber: 'border-amber-soft bg-amber-soft text-amber',
    rose: 'border-rose-soft bg-rose-soft text-rose',
    indigo: 'border-indigo-soft bg-indigo-soft text-indigo',
    subtle: 'border-surface-3 bg-surface-3 text-muted-soft',
    open: 'border-rose-soft bg-rose-soft text-rose',
    reviewed: 'border-emerald-subtle bg-emerald-subtle text-emerald-soft',
    closed: 'border-surface-3 bg-surface-3 text-muted-soft',
    outline: 'border-border bg-transparent text-mist-soft',
  }

  const sizes = {
    sm: 'px-2 py-0.5 text-[10px]',
    md: 'px-2.5 py-1 text-xs',
    lg: 'px-3 py-1.5 text-sm',
  }

  return (
    <span
      {...props}
      className={cn(
        'inline-flex items-center justify-center rounded-full border whitespace-nowrap',
        variants[variant],
        sizes[size],
        className
      )}
    >
      {children}
    </span>
  )
}

export default Badge
