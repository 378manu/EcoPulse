import { cn } from '@/utils/cn'

export function Card({
  className,
  padded = true,
  hover = false,
  borderGradient = false,
  children,
  ...props
}) {
  return (
    <div
      {...props}
      className={cn(
        'relative rounded-xl border border-border-subtle bg-surface shadow-card text-text-primary',
        padded && 'p-5',
        hover && 'transition-all duration-200 hover:border-accent-green hover:bg-surface',
        borderGradient && 'border-gradient',
        className
      )}
    >
      {children}
    </div>
  )
}

export function CardHeader({ className, children, ...props }) {
  return (
    <div {...props} className={cn('flex flex-col gap-1 mb-4', className)}>{children}</div>
  )
}

export function CardTitle({ className, children, ...props }) {
  return (
    <h3
      {...props}
      className={cn('text-sm font-semibold tracking-tight text-text-primary', className)}
    >
      {children}
    </h3>
  )
}

export function CardDescription({ className, children, ...props }) {
  return (
    <p
      {...props}
      className={cn('text-xs text-text-secondary leading-relaxed', className)}
    >
      {children}
    </p>
  )
}

export function CardContent({ className, children, ...props }) {
  return (
    <div {...props} className={cn('pt-1', className)}>{children}</div>
  )
}

export function CardFooter({ className, children, ...props }) {
  return (
    <div {...props} className={cn('mt-5 flex items-center gap-3', className)}>{children}</div>
  )
}

export default Card
