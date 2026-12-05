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
          <div className="flex flex-wrap items-center gap-2 text-xs font-medium text-text-primary">
            <MapPin className="w-4 h-4 text-accent-green shrink-0" />
            <span>
              {location.name} ({location.lat.toFixed(4)}, {location.lng.toFixed(4)})
            </span>
            {geoStatus === 'granted' && (
              <span className="rounded-full border border-border-subtle bg-accent-light px-2.5 py-0.5 text-[11px] font-medium text-text-primary">
                Browser geolocation active
              </span>
            )}
            {(geoStatus === 'denied' || geoStatus === 'unavailable') && (
              <span className="rounded-full border border-risk-moderate bg-risk-moderate-tint px-2.5 py-0.5 text-[11px] font-medium text-text-primary">
                Manual location fallback
              </span>
            )}
            {h3Index && (
              <span className="inline-flex items-center gap-1 text-[11px] font-mono text-text-secondary">
                <Hexagon className="w-3.5 h-3.5 text-accent-green shrink-0" />
                H3 Res 7: {h3Index}
              </span>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={requestGeolocation}
              disabled={geoStatus === 'requesting'}
              className="inline-flex items-center justify-center gap-1.5 min-h-[44px] rounded-lg bg-accent-green px-3.5 py-2 text-xs font-semibold text-text-primary hover:opacity-90 transition-opacity disabled:opacity-60 cursor-pointer"
            >
              <Navigation className="w-3.5 h-3.5" />
              {geoStatus === 'requesting' ? 'Locating…' : 'Use my location'}
            </button>
            {onRefresh && (
              <button
                type="button"
                onClick={onRefresh}
                disabled={loading}
                className="inline-flex items-center justify-center gap-1.5 min-h-[44px] rounded-lg border border-text-primary bg-transparent px-3.5 py-2 text-xs font-medium text-text-primary hover:bg-accent-light transition-colors disabled:opacity-60 cursor-pointer"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
                Refresh
              </button>
            )}
          </div>
        </div>

        {geoError && <p className="text-xs font-medium text-risk-very-high">{geoError}</p>}

        <div className="grid gap-3 md:grid-cols-12 items-end">
          <div className="md:col-span-5">
            <label className="block text-[11px] font-medium text-text-secondary mb-1" htmlFor="preset-location-bar">
              Manual preset location (coordinates only)
            </label>
            <select
              id="preset-location-bar"
              value={location.id === 'custom' || location.id === 'geolocation' ? '' : location.id}
              onChange={(e) => {
                if (e.target.value) selectLocation(e.target.value)
              }}
              className="w-full min-h-[44px] rounded-lg border border-border-subtle bg-background px-3 py-2 text-xs text-text-primary focus:border-text-primary focus:outline-none"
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
              <label className="block text-[11px] font-medium text-text-secondary mb-1" htmlFor="manual-lat-bar">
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
                className="w-full min-h-[44px] rounded-lg border border-border-subtle bg-background px-3 py-2 text-xs text-text-primary focus:border-text-primary focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-[11px] font-medium text-text-secondary mb-1" htmlFor="manual-lng-bar">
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
                className="w-full min-h-[44px] rounded-lg border border-border-subtle bg-background px-3 py-2 text-xs text-text-primary focus:border-text-primary focus:outline-none"
              />
            </div>
            <button
              type="submit"
              className="min-h-[44px] rounded-lg border border-text-primary bg-transparent px-3 py-2 text-xs font-medium text-text-primary hover:bg-accent-light transition-colors cursor-pointer"
            >
              Apply Coordinates
            </button>
          </form>
        </div>

        {coordError && <p className="text-xs font-medium text-risk-very-high">{coordError}</p>}
      </CardContent>
    </Card>
  )
}

export default LocationBar
