import { Gauge } from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/common/Card'
import { riskBadgeClasses } from '@/lib/riskService'
import { cn } from '@/utils/cn'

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
    <Card className={cn(className)} padded>
      <CardHeader className="mb-3 flex flex-row items-start justify-between">
        <div>
          <CardTitle>Combined Stress Index (CSI)</CardTitle>
          <p className="text-xs text-text-secondary">Backend-calculated prototype index</p>
        </div>
        <div className="flex items-center justify-center w-10 h-10 rounded-lg border border-border-subtle bg-background text-text-primary">
          <Gauge className="w-5 h-5" />
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="flex items-baseline gap-1.5">
          <span className="text-3xl font-bold text-text-primary">
            {csi != null ? Number(csi).toFixed(1) : 'Not available'}
          </span>
          {csi != null && <span className="text-sm text-text-secondary">/ 100</span>}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span
            className={cn(
              'inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wider',
              riskBadgeClasses(category)
            )}
          >
            {category}
          </span>
          <span className="text-[11px] font-mono text-text-secondary border border-border-muted bg-background rounded px-2 py-0.5">
            {methodologyVersion}
          </span>
        </div>

        <div className="grid grid-cols-2 gap-2 text-xs border-t border-border-subtle pt-3">
          <div>
            <span className="text-text-secondary block text-[11px]">Air Risk (50%)</span>
            <span className="font-semibold text-text-primary">
              {airComp != null ? `${Number(airComp).toFixed(1)} / 100` : 'Not available'}
            </span>
          </div>
          <div>
            <span className="text-text-secondary block text-[11px]">Heat Risk (50%)</span>
            <span className="font-semibold text-text-primary">
              {heatComp != null ? `${Number(heatComp).toFixed(1)} / 100` : 'Not available'}
            </span>
          </div>
        </div>

        <p className="text-xs text-text-primary bg-risk-moderate border border-border-muted rounded-lg px-3 py-2 leading-relaxed">
          {label}
        </p>
      </CardContent>
    </Card>
  )
}

export default CompoundStressCard
