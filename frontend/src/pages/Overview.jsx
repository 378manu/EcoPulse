import {
  Wind,
  ThermometerSun,
  Flame,
  TreePine,
  AlertTriangle,
} from 'lucide-react'
import { SectionTitle } from '@/components/common/SectionTitle'
import { DemoLabel } from '@/components/common/DemoLabel'
import { StatCard } from '@/components/dashboard/StatCard'
import { CompoundStressCard } from '@/components/dashboard/CompoundStressCard'
import { RiskClassificationCard } from '@/components/dashboard/RiskClassificationCard'
import { AlertList } from '@/components/dashboard/AlertList'
import { RecommendationCard } from '@/components/dashboard/RecommendationCard'
import { EnvironmentalMap } from '@/components/maps/EnvironmentalMap'
import { AirQualityTrendChart } from '@/components/charts/AirQualityTrendChart'
import { useLocationContext } from '@/hooks/locationContext'
import {
  aqiCategory,
  DEMO_ENVIRONMENT,
  DEMO_ALERTS,
  DEMO_RECOMMENDATIONS,
} from '@/lib/demoData'

export function OverviewPage() {
  const { location } = useLocationContext()
  const env = DEMO_ENVIRONMENT

  return (
    <div className="space-y-6">
      <SectionTitle
        title="Environmental overview"
        subtitle={`Neighbourhood: ${location.name}, ${location.district}`}
        action={<DemoLabel />}
      />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Air Quality Index"
          value={location.aqi}
          unit="AQI"
          trend="steady"
          trendLabel={aqiCategory(location.aqi).label}
          icon={Wind}
          status="good"
        />
        <StatCard
          title="Temperature"
          value={env.temperature}
          unit={env.temperatureUnit}
          trend="up"
          trendLabel="+1.2° vs yesterday"
          icon={ThermometerSun}
        />
        <StatCard
          title="Heat Stress Index"
          value={34}
          unit="/ 100"
          trend="up"
          trendLabel="Moderate exposure"
          icon={Flame}
        />
        <StatCard
          title="Green Coverage"
          value={env.greenCoverage}
          unit="%"
          trend="up"
          trendLabel="+2 pts vs last month"
          icon={TreePine}
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="lg:col-span-8 space-y-6">
          <div className="flex flex-col gap-3">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-mist">Neighbourhood map</h3>
              <span className="text-[10px] text-emerald-soft">Demo data</span>
            </div>
            <EnvironmentalMap center={[location.lat, location.lng]} height={260} />
          </div>
          <div className="flex flex-col gap-3">
            <h3 className="text-sm font-semibold text-mist">Air quality trend — 24 h</h3>
            <AirQualityTrendChart height={260} />
          </div>
        </div>

        <div className="lg:col-span-4 space-y-6">
          <CompoundStressCard csi={env.compoundStressIndex} />
          <RiskClassificationCard
            riskLevel={env.riskLevel}
            csi={env.compoundStressIndex}
            csiLabel={env.compoundStressIndexLabel}
          />
          <AlertList alerts={DEMO_ALERTS} />
        </div>
      </div>

      <div className="flex flex-col gap-4 lg:flex-row lg:items-start">
        <div className="flex-1">
          <SectionTitle
            title="Location-based recommendations"
            subtitle="Tailored to the selected neighbourhood"
            action={<DemoLabel />}
          />
        </div>
      </div>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {DEMO_RECOMMENDATIONS.map((rec) => (
          <RecommendationCard key={rec.id} recommendation={rec} />
        ))}
      </div>

      <div className="mt-6 flex items-center gap-1.5 text-[10px] text-muted-soft">
        <AlertTriangle className="w-3 h-3 shrink-0" />
        <span>
          All values on this page are demonstration data for the Phase 1 frontend prototype and do
          not reflect live environmental measurements.
        </span>
      </div>
    </div>
  )
}

export default OverviewPage
