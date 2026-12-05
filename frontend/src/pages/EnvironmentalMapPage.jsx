import { useState, useEffect, useRef } from 'react'
import { Hexagon, MapPin } from 'lucide-react'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/common/Card'
import { SectionTitle } from '@/components/common/SectionTitle'
import { EnvironmentalMap } from '@/components/maps/EnvironmentalMap'
import { useLocationContext } from '@/hooks/locationContext'
import { PRESET_LOCATIONS } from '@/lib/presetLocations'

const GEOGRAPHIC_LEVELS = {
  INDIA: { label: 'India', center: [20.5937, 78.9629], zoom: 5 },
  KARNATAKA: { label: 'Karnataka', center: [15.3173, 75.7139], zoom: 7 },
  BENGALURU: { label: 'Bengaluru', center: [12.9716, 77.5946], zoom: 11 },
  NEIGHBOURHOOD: { label: 'Neighbourhood' },
}

export function EnvironmentalMapPage() {
  const [geoLevel, setGeoLevel] = useState('BENGALURU')
  const { location, selectLocation, selectionVersion } = useLocationContext()
  const initialSelectionVersion = useRef(selectionVersion)

  useEffect(() => {
    if (selectionVersion !== initialSelectionVersion.current) {
      setGeoLevel('NEIGHBOURHOOD')
    }
  }, [selectionVersion])

  const currentLevel = geoLevel === 'NEIGHBOURHOOD'
    ? { center: [location.lat, location.lng], zoom: 14 }
    : GEOGRAPHIC_LEVELS[geoLevel]
  const neighborhoodList = PRESET_LOCATIONS.filter((l) => l.district.includes('Bengaluru'))

  return (
    <div className="flex flex-col h-screen">
      <div className="flex-1 relative min-h-0">
        <EnvironmentalMap
          center={currentLevel.center}
          zoom={currentLevel.zoom}
          latitude={location.lat}
          longitude={location.lng}
          kRing={1}
          recenterKey={`${geoLevel}-${selectionVersion}`}
          className="absolute inset-0"
        />

        <aside
          className="absolute right-0 top-0 bottom-0 z-20 w-full md:w-80 flex flex-col border-l border-border bg-surface/95 backdrop-blur-md shadow-lg"
        >
          <div className="p-5 border-b border-border-soft">
            <SectionTitle
              title="Geographic Navigation"
              subtitle="India → Karnataka → Bengaluru → Neighbourhood"
            />
          </div>

          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            <div className="rounded-lg border border-border-soft bg-surface-2 p-3 space-y-2">
              <p className="text-xs font-medium text-mist">Geographic Level</p>
              <select
                value={geoLevel}
                onChange={(e) => setGeoLevel(e.target.value)}
                className="w-full bg-surface-3 border border-border-soft rounded px-2 py-1 text-sm text-mist focus:outline-none focus:ring-1 focus:ring-emerald-500"
                aria-label="Select geographic level"
              >
                <option value="INDIA">🇮🇳 India</option>
                <option value="KARNATAKA">Karnataka</option>
                <option value="BENGALURU">Bengaluru</option>
                <option value="NEIGHBOURHOOD">Neighbourhood</option>
              </select>
            </div>

            {(geoLevel === 'BENGALURU' || geoLevel === 'NEIGHBOURHOOD') && (
              <div className="rounded-lg border border-border-soft bg-surface-2 p-3 space-y-2">
                <p className="text-xs font-medium text-mist">Neighbourhood Selector</p>
                <div className="grid grid-cols-2 gap-1 max-h-48 overflow-y-auto">
                  {neighborhoodList.map(n => (
                    <button
                      key={n.id}
                      type="button"
                      aria-pressed={location.id === n.id}
                      onClick={() => {
                        selectLocation(n.id)
                        setGeoLevel('NEIGHBOURHOOD')
                      }}
                      className={`text-left text-xs px-2 py-1 rounded border transition-colors ${
                        location.id === n.id
                          ? 'bg-emerald-500/20 border-emerald-500 text-mist font-medium'
                          : 'bg-surface-3 border-border-soft text-muted hover:bg-surface-2 hover:text-mist'
                      }`}
                    >
                      <MapPin className="w-3 h-3 inline mr-1" />
                      {n.name}
                    </button>
                  ))}
                </div>
              </div>
            )}

            <div className="space-y-3">
              <div className="rounded-lg border border-border-soft bg-surface-2 p-3 text-xs text-muted-soft">
                Click a hexagon on the map to inspect H3 cell details:
                centre coordinates, risk scores, observation counts,
                data quality and provenance.
              </div>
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
                  <span className="text-muted">H3 hexagonal risk overlay</span>
                </div>
                <p className="text-[10px] text-muted italic">
                  Hexagons are coloured by the selected risk metric
                  (air pollution, heat stress, or compound stress/CSI).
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