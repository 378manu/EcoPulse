import { Gauge } from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/common/Card'
import { csiLabel } from '@/lib/demoData'
import { cn } from '@/utils/cn'

export function CompoundStressCard({ csi = 34, className, demo = true }) {
  const label = csiLabel(csi)
  const color =
    csi <= 25
      ? 'text-emerald-soft border-emerald-subtle bg-emerald-subtle'
      : csi <= 50
      ? 'text-amber border-amber-soft bg-amber-soft'
      : 'text-rose border-rose-soft bg-rose-soft'

  return (
    <Card className={cn(className)} padded borderGradient>
      <CardHeader className="mb-3 flex items-start justify-between">
        <div>
          <CardTitle>Compound Stress Index</CardTitle>
          <p className="text-xs text-muted">Aggregate environmental pressure score</p>
        </div>
        <div className="flex items-center justify-center w-10 h-10 rounded-lg border border-border-soft bg-surface-2 text-muted">
          <Gauge className="w-5 h-5" />
        </div>
      </CardHeader>
      <CardContent>
        <div className="flex items-baseline gap-1 mb-1">
          <span className="text-3xl font-bold text-mist">{csi}</span>
          <span className="text-sm text-muted">/ 100</span>
        </div>
        <div className="flex items-center gap-2">
          <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider ${color}`}>
            {label}
          </span>
        </div>
        <p className="mt-3 text-xs text-muted leading-relaxed">
          Based on air quality, thermal stress, green coverage and runoff indicators for the
          selected neighbourhood.
        </p>
      </CardContent>
      {demo && (
        <div className="mt-4 flex items-center gap-1.5">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-soft" />
          <span className="text-[10px] text-emerald-soft">Demo data</span>
        </div>
      )}
    </Card>
  )
}

export default CompoundStressCard
