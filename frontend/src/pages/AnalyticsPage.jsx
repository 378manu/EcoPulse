import {
  Box,
  AlertTriangle,
  Gauge,
  TreePine,
  Brain,
} from 'lucide-react'
import { SectionTitle } from '@/components/common/SectionTitle'
import { DemoLabel } from '@/components/common/DemoLabel'
import { StatCard } from '@/components/dashboard/StatCard'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/common/Card'
import { RiskComparisonChart } from '@/components/charts/RiskComparisonChart'
import { DEMO_ANALYTICS } from '@/lib/demoData'

export function AnalyticsPage() {
  const a = DEMO_ANALYTICS

  return (
    <div className="space-y-6">
      <SectionTitle
        title="Environmental analytics"
        subtitle="Neighbourhood risk comparisons and indicators"
        action={<DemoLabel />}
      />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Monitoring points"
          value={a.totalMonitoringPoints}
          icon={Box}
          trend="steady"
          trendLabel="Active"
        />
        <StatCard
          title="Active alerts"
          value={a.activeAlerts}
          icon={AlertTriangle}
          trend="down"
          trendLabel="2 resolved this week"
        />
        <StatCard
          title="Average AQI"
          value={a.averageAQI}
          trend="down"
          trendLabel="Improving"
          icon={Gauge}
        />
        <StatCard
          title="Green space"
          value={a.greenSpacePercent}
          unit="%"
          trend="up"
          trendLabel="Canopy coverage"
          icon={TreePine}
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="lg:col-span-7 space-y-6">
          <div className="flex flex-col gap-3">
            <h3 className="text-sm font-semibold text-mist">Risk comparison by domain</h3>
            <span className="text-[10px] text-emerald-soft">Demo data</span>
          </div>
          <Card padded>
            <CardContent>
              <RiskComparisonChart height="340" />
            </CardContent>
          </Card>
        </div>

        <div className="lg:col-span-5 space-y-6">
          <Card padded borderGradient>
            <CardHeader>
              <CardTitle>AI-powered anomaly detection</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-muted mb-3">
                Automated detection of unusual environmental patterns will be available in a later
                phase. No anomaly scoring is computed in this prototype.
              </p>
              <div className="flex items-center gap-3 rounded-lg border border-border-soft bg-surface-2 p-3">
                <Brain className="w-5 h-5 text-indigo shrink-0" />
                <div>
                  <p className="text-xs font-medium text-mist">Coming in Phase 2</p>
                  <p className="text-[10px] text-muted">Compound pattern recognition across air, thermal and runoff signals.</p>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card padded>
            <CardHeader>
              <CardTitle>Environmental trends</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-muted">
                Trend modelling and prediction views are planned for a later phase. Current readings
                use the demonstration dataset above.
              </p>
            </CardContent>
          </Card>
        </div>
      </div>

      <div className="mt-4 flex items-center gap-1.5 text-[10px] text-muted-soft italic">
        Demonstration data — not live measurements
      </div>
    </div>
  )
}

export default AnalyticsPage
