import { Card, CardHeader, CardTitle, CardContent } from '@/components/common/Card'
import { RiskBadge } from '@/components/dashboard/RiskBadge'
import { TriangleAlert, ShieldCheck, Gauge } from 'lucide-react'
import { cn } from '@/utils/cn'

export function RiskClassificationCard({ riskLevel, csi, csiLabel, className, demo = true }) {
  const levelKey = String(riskLevel).toLowerCase()
  const levelIcons = {
    low: ShieldCheck,
    moderate: TriangleAlert,
    high: TriangleAlert,
    severe: TriangleAlert,
  }
  const LevelIcon = levelIcons[levelKey] || ShieldCheck

  return (
    <Card className={cn(className)} padded borderGradient>
      <CardHeader className="mb-3">
        <CardTitle>Environmental risk classification</CardTitle>
      </CardHeader>
      <CardContent className="grid grid-cols-2 gap-4">
        <div className="flex flex-col gap-2">
          <div className="flex items-center justify-between">
            <span className="text-xs text-muted">Overall risk</span>
            <RiskBadge level={levelKey} />
          </div>
          <div className="pt-2 flex items-center gap-2">
            <LevelIcon className="w-4 h-4 text-muted-soft shrink-0" />
            <span className="text-sm text-mist-soft">
              {levelKey.charAt(0).toUpperCase() + levelKey.slice(1)} risk for the selected neighbourhood
            </span>
          </div>
        </div>
        <div className="flex flex-col gap-2">
          <div className="flex items-center justify-between">
            <span className="text-xs text-muted">Compound Stress Index</span>
            <span className="text-sm font-semibold text-mist">{csi} / 100</span>
          </div>
          <div className="pt-2 flex items-center gap-2">
            <Gauge className="w-4 h-4 text-muted-soft shrink-0" />
            <span className="text-sm text-mist-soft">{csiLabel}</span>
          </div>
        </div>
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

export default RiskClassificationCard
