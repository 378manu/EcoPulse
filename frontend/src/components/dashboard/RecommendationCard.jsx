import { ArrowRight, Wind, Sun, TreePine } from 'lucide-react'
import { cn } from '@/utils/cn'

const ICONS = {
  'Air Quality': Wind,
  'Heat & Climate': Sun,
  'Green Space': TreePine,
}

export function RecommendationCard({ recommendation, className }) {
  const Icon = ICONS[recommendation.category] || Wind

  return (
    <article
      className={cn(
        'group flex items-start gap-3 rounded-lg border border-border-soft bg-surface-2 p-4 hover:bg-surface-3 transition-colors',
        className
      )}
    >
      <div className="flex shrink-0 items-center justify-center w-9 h-9 rounded-lg border border-border-soft bg-surface-3 text-muted transition-colors group-hover:border-emerald-subtle group-hover:text-emerald-soft">
        <Icon className="w-4 h-4" />
      </div>
      <div className="flex-1">
        <h4 className="text-sm font-semibold text-mist">{recommendation.title}</h4>
        <p className="text-xs text-muted mt-1 leading-relaxed">{recommendation.body}</p>
        <span className="inline-block mt-3 text-[10px] font-semibold text-emerald-soft uppercase tracking-wider">
          {recommendation.category}
        </span>
      </div>
      <ArrowRight className="w-3 h-3 text-muted-soft shrink-0 transition-transform group-hover:translate-x-0.5" />
    </article>
  )
}

export default RecommendationCard
