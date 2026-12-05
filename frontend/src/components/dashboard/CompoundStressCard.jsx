import { Gauge } from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/common/Card'
import { cn } from '@/utils/cn'

function categoryBadgeStyle(category) {
  switch (String(category || '').toLowerCase()) {
    case 'low':
      return 'text-emerald-soft border-emerald-subtle bg-emerald-subtle'
    case 'moderate':
      return 'text-amber border-amber-soft bg-amber-soft'
    case 'elevated':
    case 'high':
    case 'very high':
      return 'text-rose border-rose-soft bg-rose-soft'
    default:
      return 'text-muted border-border-soft bg-surface-3'
  }
}

export function CompoundStressCard({ compoundStress, className }) {
  const valid = Boolean(compoundStress?.valid && compoundStress?.csi != null)
  const csi = valid ? compoundStress.csi : null
  const category = valid ? compoundStress.category : 'Not available'
  const airComp = compoundStress?.air_component
  const heatComp = compoundStress?.heat_component
  const methodologyVersion = compoundStress?.methodology_version || 'csi-prototype-v1'
  const label =
    compoundStress?.label || 'Prototype index. Not a validated or medical score.'

  return (
    <Card className={cn(className)} padded borderGradient>
      <CardHeader className="mb-3 flex items-start justify-between">
        <div>
          <CardTitle>Combined Stress Index (CSI)</CardTitle>
          <p className="text-xs text-muted">Backend-calculated prototype index</p>
        </div>
        <div className="flex items-center justify-center w-10 h-10 rounded-lg border border-border-soft bg-surface-2 text-muted">
          <Gauge className="w-5 h-5" />
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="flex items-baseline gap-1.5">
          <span className="text-3xl font-bold text-mist">
            {csi != null ? Number(csi).toFixed(1) : 'Not available'}
          </span>
          {csi != null && <span className="text-sm text-muted">/ 100</span>}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span
            className={cn(
              'inline-flex items-center rounded-full border px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider',
              categoryBadgeStyle(category)
            )}
          >
            {category}
          </span>
          <span className="text-[10px] font-mono text-muted-soft border border-border-soft rounded px-1.5 py-0.5">
            {methodologyVersion}
          </span>
        </div>

        <div className="grid grid-cols-2 gap-2 text-xs border-t border-border-soft pt-3">
          <div>
            <span className="text-muted-soft block text-[10px]">Air Risk (50%)</span>
            <span className="font-semibold text-mist">
              {airComp != null ? `${Number(airComp).toFixed(1)} / 100` : 'Not available'}
            </span>
          </div>
          <div>
            <span className="text-muted-soft block text-[10px]">Heat Risk (50%)</span>
            <span className="font-semibold text-mist">
              {heatComp != null ? `${Number(heatComp).toFixed(1)} / 100` : 'Not available'}
            </span>
          </div>
        </div>

        <p className="text-[11px] text-amber leading-relaxed border-t border-border-soft pt-2">
          {label}
        </p>
      </CardContent>
    </Card>
  )
}

export default CompoundStressCard
