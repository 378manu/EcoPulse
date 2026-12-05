import { useEffect, useState } from 'react'
import {
  Wind,
  Wind as WindIcon,
  Droplets,
  Factory,
} from 'lucide-react'
import { SectionTitle } from '@/components/common/SectionTitle'
import { DemoLabel } from '@/components/common/DemoLabel'
import { StatCard } from '@/components/dashboard/StatCard'
import { Card, CardContent, CardFooter } from '@/components/common/Card'
import { AirQualityTrendChart } from '@/components/charts/AirQualityTrendChart'
import { Badge } from '@/components/common/Badge'
import { useLocationContext } from '@/hooks/locationContext'
import { aqiCategory } from '@/lib/demoData'
import { fetchObservations, pollutantsFromObservations } from '@/lib/apiService'

export function AirQualityPage() {
  const { location } = useLocationContext()
  const [pollutants, setPollutants] = useState(null)

  useEffect(() => {
    let cancelled = false
    fetchObservations({ parameterName: 'pm2.5' })
      .then((result) => {
        if (!cancelled) {
          setPollutants((result.ok ? pollutantsFromObservations(result.observations) : null))
        }
      })
      .catch(() => {
        // Network/API failure: keep demo fallback state.
      })
    return () => {
      cancelled = true
    }
  }, [])

  const pollutantList = pollutants ?? [
    { name: 'PM2.5', value: 9, unit: 'µg/m³', limit: 25, status: 'Within guideline' },
    { name: 'PM10', value: 16, unit: 'µg/m³', limit: 50, status: 'Within guideline' },
    { name: 'NO₂', value: 21, unit: 'µg/m³', limit: 40, status: 'Within guideline' },
    { name: 'O₃', value: 68, unit: 'µg/m³', limit: 100, status: 'Within guideline' },
    { name: 'SO₂', value: 4, unit: 'µg/m³', limit: 20, status: 'Within guideline' },
  ]

  return (
    <div className="space-y-6">
      <SectionTitle
        title="Air quality"
        subtitle={`Current readings for ${location.name}`}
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
        />
        <StatCard
          title="PM2.5"
          value="9"
          unit="µg/m³"
          trend="down"
          trendLabel="Within guideline"
          icon={Droplets}
        />
        <StatCard
          title="PM10"
          value="16"
          unit="µg/m³"
          trend="down"
          trendLabel="Within guideline"
          icon={WindIcon}
        />
        <StatCard
          title="NO₂"
          value="21"
          unit="µg/m³"
          trend="up"
          trendLabel="Within guideline"
          icon={Factory}
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="lg:col-span-7 space-y-6">
          <div className="flex flex-col gap-3">
            <h3 className="text-sm font-semibold text-mist">Air quality trend — 24 h</h3>
            <span className="text-[10px] text-emerald-soft">Demo data</span>
          </div>
          <AirQualityTrendChart height={320} />
        </div>

        <div className="lg:col-span-5 space-y-6">
          <div className="flex flex-col gap-3">
            <h3 className="text-sm font-semibold text-mist">Pollutant breakdown</h3>
            <span className="text-[10px] text-emerald-soft">Live observations if API available, otherwise demo data</span>
          </div>
          <Card padded>
            <CardContent>
              <div className="space-y-3">
                {pollutantList.map((p) => (
                  <div key={p.name} className="flex items-center justify-between gap-3 border-b border-border-soft pb-3 last:border-0 last:pb-0">
                    <div className="flex flex-col">
                      <p className="text-xs font-medium text-mist">{p.name}</p>
                      <p className="text-[10px] text-muted">{p.unit}</p>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-semibold text-mist">{p.value}</span>
                      <Badge size="sm" variant="outline">
                        {p.status}
                      </Badge>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
            <CardFooter className="pt-3">
              <p className="text-[10px] text-muted-soft">
                Guideline limits: PM2.5 25 µg/m³ · PM10 50 µg/m³ · NO₂ 40 µg/m³ · O₃ 100 µg/m³ ·
                SO₂ 20 µg/m³
              </p>
            </CardFooter>
          </Card>
        </div>
      </div>

      <div className="mt-4 flex items-center gap-1.5 text-[10px] text-muted-soft italic">
        {pollutants ? 'Live observations from backend' : 'Demonstration data — not live measurements'}
      </div>
    </div>
  )
}

export default AirQualityPage
