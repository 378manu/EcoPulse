import {
  MapPin,
  Hexagon,
} from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/common/Card'
import { SectionTitle } from '@/components/common/SectionTitle'
import { EnvironmentalMap } from '@/components/maps/EnvironmentalMap'
import { RiskBadge } from '@/components/dashboard/RiskBadge'
import { DEMO_LOCATIONS } from '@/lib/demoData'

const mapMarkers = DEMO_LOCATIONS.map((loc) => ({
  id: loc.id,
  lat: loc.lat,
  lng: loc.lng,
  label: `${loc.name} — AQI ${loc.aqi} (sample point)`,
}))

export function EnvironmentalMapPage() {
  return (
    <div className="flex flex-col h-screen">
      <div className="flex-1 relative min-h-0">
        <EnvironmentalMap className="absolute inset-0" height="100%" markers={mapMarkers} />

        <aside
          className="absolute right-0 top-0 bottom-0 z-20 w-full md:w-80 flex flex-col border-l border-border bg-surface/95 backdrop-blur-md shadow-lg"
        >
          <div className="p-5 border-b border-border-soft">
            <SectionTitle
              title="Sample monitoring points"
              subtitle="Demonstration data — not live measurements"
            />
          </div>
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            <div className="space-y-3">
              {mapMarkers.map((m) => {
                const loc = DEMO_LOCATIONS.find((l) => l.id === m.id)
                return (
                  <div
                    key={m.id}
                    className="flex items-start gap-3 rounded-lg border border-border-soft bg-surface-2 p-3 hover:bg-surface-3 transition-colors group"
                  >
                    <div className="flex shrink-0 items-center justify-center w-8 h-8 rounded-lg border border-border-soft bg-surface-3 text-muted">
                      <MapPin className="w-4 h-4" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center justify-between gap-2">
                        <p className="text-sm font-semibold text-mist truncate">{loc.name}</p>
                        <RiskBadge level={loc.aqi <= 50 ? 'low' : loc.aqi <= 100 ? 'moderate' : 'high'} />
                      </div>
                      <p className="text-xs text-muted truncate">{loc.district} district</p>
                      <div className="mt-1 flex items-center gap-2 text-xs text-muted-soft">
                        <span>lat {loc.lat.toFixed(4)}</span>
                        <span className="w-px h-3 bg-border-soft" />
                        <span>lng {loc.lng.toFixed(4)}</span>
                        <span className="w-px h-3 bg-border-soft" />
                        <span>AQI {loc.aqi}</span>
                      </div>
                    </div>
                  </div>
                )
              })}
            </div>
          </div>
          <div className="p-4 border-t border-border-soft">
            <Card padded>
              <CardHeader>
                <CardTitle>Map layers</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex items-center gap-2">
                  <div className="w-3 h-3 rounded-full border border-emerald-subtle bg-emerald-subtle" />
                  <span className="text-xs text-mist-soft">Base map (OpenStreetMap)</span>
                </div>
                <div className="flex items-center gap-2 text-xs">
                  <Hexagon className="w-3 h-3 text-muted-soft" />
                  <span className="text-muted">H3 hexagonal risk overlay — Phase 2</span>
                </div>
                <p className="text-[10px] text-muted italic">
                  Markers are sample demonstration points labelled accordingly.
                </p>
              </CardContent>
            </Card>
          </div>
        </aside>
      </div>
    </div>
  )
}

export default EnvironmentalMapPage
