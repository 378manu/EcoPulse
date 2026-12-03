import {
  ThermometerSun,
  Droplets,
  Flame,
  CloudSun,
} from 'lucide-react'
import { SectionTitle } from '@/components/common/SectionTitle'
import { DemoLabel } from '@/components/common/DemoLabel'
import { StatCard } from '@/components/dashboard/StatCard'
import { Card, CardContent } from '@/components/common/Card'
import { TemperatureTrendChart } from '@/components/charts/TemperatureTrendChart'
import { HeatStressChart } from '@/components/charts/HeatStressChart'
import { cn } from '@/utils/cn'
import { useLocationContext } from '@/hooks/locationContext'
import { DEMO_ENVIRONMENT, DEMO_HEAT_STRESS } from '@/lib/demoData'

export function HeatClimatePage() {
  const { location } = useLocationContext()
  const env = DEMO_ENVIRONMENT

  return (
    <div className="space-y-6">
      <SectionTitle
        title="Heat & climate"
        subtitle={`Thermal conditions for ${location.name}`}
        action={<DemoLabel />}
      />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Temperature"
          value={env.temperature}
          unit={env.temperatureUnit}
          trend="up"
          trendLabel="+1.2° vs yesterday"
          icon={ThermometerSun}
        />
        <StatCard
          title="Feels like"
          value={env.feelsLike}
          unit={env.temperatureUnit}
          trend="down"
          trendLabel="-0.6° vs actual"
          icon={CloudSun}
        />
        <StatCard
          title="Humidity"
          value={env.humidity}
          unit="%"
          trend="steady"
          trendLabel="Comfortable range"
          icon={Droplets}
        />
        <StatCard
          title="Heat Stress Index"
          value={34}
          unit="/ 100"
          trend="up"
          trendLabel="Moderate exposure"
          icon={Flame}
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="lg:col-span-6 space-y-6">
          <div className="flex flex-col gap-3">
            <h3 className="text-sm font-semibold text-mist">Temperature trend — 24 h</h3>
            <span className="text-[10px] text-emerald-soft">Demo data</span>
          </div>
          <Card padded>
            <CardContent>
              <TemperatureTrendChart height="300px" />
            </CardContent>
          </Card>
        </div>

        <div className="lg:col-span-6 space-y-6">
          <div className="flex flex-col gap-3">
            <h3 className="text-sm font-semibold text-mist">Heat stress by time of day</h3>
            <span className="text-[10px] text-emerald-soft">Demo data</span>
          </div>
          <Card padded>
            <CardContent>
              <HeatStressChart height="300px" />
            </CardContent>
          </Card>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {DEMO_HEAT_STRESS.map((item) => (
          <Card key={item.hour} padded className="hover:bg-surface-3 transition-colors border-gradient">
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-xs text-muted font-medium uppercase tracking-wider">{item.hour}:00</p>
                <p className="text-lg font-bold text-mist">{item.stress}</p>
              </div>
              <div className="text-right">
                <p className={cn(
                  'text-[10px] font-semibold',
                  item.stress >= 30 ? 'text-amber' : 'text-emerald-soft'
                )}>
                  {item.label}
                </p>
              </div>
            </div>
          </Card>
        ))}
      </div>

      <div className="mt-4 flex items-center gap-1.5 text-[10px] text-muted-soft italic">
        Demonstration data — not live measurements
      </div>
    </div>
  )
}

export default HeatClimatePage
