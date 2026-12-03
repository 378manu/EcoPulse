import { cn } from '@/utils/cn'

export function RiskBadge({ level, className }) {
  const variants = {
    low: 'border-emerald-subtle bg-emerald-subtle text-emerald-soft',
    moderate: 'border-amber-soft bg-amber-soft text-amber',
    high: 'border-rose-soft bg-rose-soft text-rose',
    severe: 'border-rose-soft bg-rose-soft text-rose',
  }
  return (
    <span
      className={cn(
        'inline-flex items-center rounded-full border px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider',
        variants[level] || variants.moderate,
        className
      )}
    >
      {level.charAt(0).toUpperCase() + level.slice(1)}
    </span>
  )
}

export default RiskBadge
