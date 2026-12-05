import { cn } from '@/utils/cn'

export function SectionTitle({ className, title, subtitle, action, ...props }) {
  return (
    <div {...props} className={cn('flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3', className)}>
      <div className="flex flex-col gap-1">
        {title && (
          <h2 className="text-xl sm:text-2xl font-bold tracking-tight text-text-primary">
            {title}
          </h2>
        )}
        {subtitle && <p className="text-xs sm:text-sm text-text-secondary">{subtitle}</p>}
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  )
}

export default SectionTitle
