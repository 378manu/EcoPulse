import { MapPin, Navigation, RefreshCw } from 'lucide-react'
import { Card, CardContent } from '@/components/common/Card'
import { useLocationContext } from '@/hooks/locationContext'

export function LocationBar({ h3Index = null, loading = false, onRefresh = null }) {
  const {
    location,
    locations,
    selectLocation,
    requestGeolocation,
    geoStatus,
    geoError,
  } = useLocationContext()

  return (
    <Card padded>
      <CardContent className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2 text-xs font-medium text-text-primary">
            <MapPin className="w-4 h-4 text-accent-green shrink-0" />
            <span>
              {location.source === 'geolocation' ? (
                <>
                  Exact location:{' '}
                  <strong>
                    {location.exactAddress ||
                      [location.name, location.district].filter(Boolean).join(', ')}
                  </strong>
                </>
              ) : (
                <>
                  Approx. location: <strong>{location.name}</strong>
                  {location.district ? ` · ${location.district}` : ''}
                </>
              )}
            </span>
            {geoStatus === 'granted' && (
              <span className="rounded-full border border-border-subtle bg-accent-light px-2.5 py-0.5 text-[11px] font-medium text-text-primary">
                Exact location detected
              </span>
            )}
            {(geoStatus === 'denied' || geoStatus === 'unavailable') && (
              <span className="rounded-full border border-risk-moderate bg-risk-moderate-tint px-2.5 py-0.5 text-[11px] font-medium text-text-primary">
                Manual area selection
              </span>
            )}
            {h3Index && (
              <span className="text-[11px] text-text-secondary">
                Neighbourhood zone active
              </span>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={requestGeolocation}
              disabled={geoStatus === 'requesting'}
              className="inline-flex items-center justify-center gap-1.5 min-h-[44px] rounded-lg bg-accent-green px-3.5 py-2 text-xs font-semibold text-on-accent hover:opacity-90 transition-opacity disabled:opacity-60 cursor-pointer"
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

        <div>
          <label className="block text-[11px] font-medium text-text-secondary mb-1" htmlFor="preset-location-bar">
            Approximate neighbourhood area
          </label>
          <select
            id="preset-location-bar"
            value={location.id === 'custom' || location.id === 'geolocation' ? '' : location.id}
            onChange={(e) => {
              if (e.target.value) selectLocation(e.target.value)
            }}
            className="w-full sm:max-w-sm min-h-[44px] rounded-lg border border-border-subtle bg-background px-3 py-2 text-xs text-text-primary focus:border-text-primary focus:outline-none"
          >
            <option value="" disabled>
              Select an approximate location…
            </option>
            {locations.map((loc) => (
              <option key={loc.id} value={loc.id}>
                {loc.name} ({loc.district})
              </option>
            ))}
          </select>
        </div>
      </CardContent>
    </Card>
  )
}

export default LocationBar
