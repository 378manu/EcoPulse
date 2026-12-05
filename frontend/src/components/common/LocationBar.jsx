import { useState } from 'react'
import { MapPin, Navigation, RefreshCw, Hexagon } from 'lucide-react'
import { Card, CardContent } from '@/components/common/Card'
import { useLocationContext } from '@/hooks/locationContext'

export function LocationBar({ h3Index = null, loading = false, onRefresh = null }) {
  const {
    location,
    locations,
    selectLocation,
    setManualCoordinates,
    requestGeolocation,
    geoStatus,
    geoError,
  } = useLocationContext()

  const coordKey = `${location.lat},${location.lng}`
  const [coordEdits, setCoordEdits] = useState(null)
  const [coordError, setCoordError] = useState(null)

  const manualLat = coordEdits?.key === coordKey ? coordEdits.lat : String(location.lat)
  const manualLng = coordEdits?.key === coordKey ? coordEdits.lng : String(location.lng)

  const handleManualSubmit = (e) => {
    e.preventDefault()
    const ok = setManualCoordinates(manualLat, manualLng, 'Manual location')
    if (!ok) {
      setCoordError('Enter valid coordinates: latitude [-90, 90], longitude [-180, 180].')
      return
    }
    setCoordError(null)
    setCoordEdits(null)
  }

  return (
    <Card padded>
      <CardContent className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2 text-xs font-medium text-mist">
            <MapPin className="w-4 h-4 text-emerald-soft" />
            <span>
              {location.name} ({location.lat.toFixed(4)}, {location.lng.toFixed(4)})
            </span>
            {geoStatus === 'granted' && (
              <span className="rounded-full border border-emerald-subtle bg-emerald-subtle px-2 py-0.5 text-[10px] text-emerald-soft">
                Browser geolocation active
              </span>
            )}
            {(geoStatus === 'denied' || geoStatus === 'unavailable') && (
              <span className="rounded-full border border-amber-soft bg-amber-soft px-2 py-0.5 text-[10px] text-amber">
                Manual location fallback
              </span>
            )}
            {h3Index && (
              <span className="inline-flex items-center gap-1 text-[11px] font-mono text-muted-soft">
                <Hexagon className="w-3.5 h-3.5 text-emerald-soft" />
                H3 Res 7: {h3Index}
              </span>
            )}
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={requestGeolocation}
              disabled={geoStatus === 'requesting'}
              className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-subtle bg-emerald-subtle px-3 py-1.5 text-xs font-medium text-emerald-soft hover:bg-surface-3 transition-colors disabled:opacity-60"
            >
              <Navigation className="w-3.5 h-3.5" />
              {geoStatus === 'requesting' ? 'Locating…' : 'Use my location'}
            </button>
            {onRefresh && (
              <button
                type="button"
                onClick={onRefresh}
                disabled={loading}
                className="inline-flex items-center gap-1.5 rounded-lg border border-border-soft bg-surface-3 px-3 py-1.5 text-xs font-medium text-mist hover:bg-surface-2 transition-colors disabled:opacity-60"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
                Refresh
              </button>
            )}
          </div>
        </div>

        {geoError && <p className="text-xs text-amber">{geoError}</p>}

        <div className="grid gap-3 md:grid-cols-12 items-end">
          <div className="md:col-span-5">
            <label className="block text-[11px] text-muted-soft mb-1" htmlFor="preset-location-bar">
              Manual preset location (coordinates only)
            </label>
            <select
              id="preset-location-bar"
              value={location.id === 'custom' || location.id === 'geolocation' ? '' : location.id}
              onChange={(e) => {
                if (e.target.value) selectLocation(e.target.value)
              }}
              className="w-full rounded-lg border border-border-soft bg-surface-3 px-3 py-2 text-xs text-mist focus:border-emerald focus:outline-none"
            >
              <option value="" disabled>
                Select a preset location…
              </option>
              {locations.map((loc) => (
                <option key={loc.id} value={loc.id}>
                  {loc.name} ({loc.district})
                </option>
              ))}
            </select>
          </div>

          <form
            onSubmit={handleManualSubmit}
            className="md:col-span-7 grid grid-cols-1 sm:grid-cols-3 gap-2 items-end"
          >
            <div>
              <label className="block text-[11px] text-muted-soft mb-1" htmlFor="manual-lat-bar">
                Latitude
              </label>
              <input
                id="manual-lat-bar"
                type="number"
                step="any"
                value={manualLat}
                onChange={(e) =>
                  setCoordEdits({ key: coordKey, lat: e.target.value, lng: manualLng })
                }
                className="w-full rounded-lg border border-border-soft bg-surface-3 px-3 py-2 text-xs text-mist focus:border-emerald focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-[11px] text-muted-soft mb-1" htmlFor="manual-lng-bar">
                Longitude
              </label>
              <input
                id="manual-lng-bar"
                type="number"
                step="any"
                value={manualLng}
                onChange={(e) =>
                  setCoordEdits({ key: coordKey, lat: manualLat, lng: e.target.value })
                }
                className="w-full rounded-lg border border-border-soft bg-surface-3 px-3 py-2 text-xs text-mist focus:border-emerald focus:outline-none"
              />
            </div>
            <button
              type="submit"
              className="rounded-lg border border-border-soft bg-surface-3 px-3 py-2 text-xs font-medium text-mist hover:bg-surface-2 transition-colors"
            >
              Apply Coordinates
            </button>
          </form>
        </div>

        {coordError && <p className="text-xs text-rose">{coordError}</p>}
      </CardContent>
    </Card>
  )
}

export default LocationBar
