import { MapPin, Navigation, RefreshCw, Database } from 'lucide-react'
import { Card, CardContent } from '@/components/common/Card'
import { useLocationContext } from '@/hooks/locationContext'
import { cn } from '@/utils/cn'

export function LocationBar({ h3Index = null, loading = false, onRefresh = null }) {
  const {
    location,
    locations,
    snapshotLocations = [],
    dataSourceMode = 'live',
    setDataSourceMode = () => {},
    selectLocation,
    requestGeolocation,
    geoStatus,
    geoError,
  } = useLocationContext()

  const isSnapshot = dataSourceMode === 'snapshot'

  return (
    <Card padded>
      <CardContent className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-2 text-xs font-medium text-text-primary">
            {isSnapshot ? (
              <Database className="w-4 h-4 text-accent-green shrink-0" />
            ) : (
              <MapPin className="w-4 h-4 text-accent-green shrink-0" />
            )}
            <span>
              {isSnapshot ? (
                <>
                  Delhi snapshot location: <strong>{location.name}</strong>
                  {location.district ? ` · ${location.district}` : ''}
                </>
              ) : location.source === 'geolocation' ? (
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
            {!isSnapshot && geoStatus === 'granted' && (
              <span className="rounded-full border border-border-subtle bg-accent-light px-2.5 py-0.5 text-[11px] font-medium text-text-primary">
                Exact location detected
              </span>
            )}
            {!isSnapshot && (geoStatus === 'denied' || geoStatus === 'unavailable') && (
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
            <div
              className="inline-flex rounded-lg border border-border-subtle bg-background p-0.5"
              role="group"
              aria-label="Data source mode"
            >
              <button
                type="button"
                aria-pressed={!isSnapshot}
                onClick={() => setDataSourceMode('live')}
                className={cn(
                  'min-h-[38px] rounded-md px-3 py-1.5 text-xs font-medium transition-colors cursor-pointer',
                  !isSnapshot
                    ? 'bg-accent-green text-on-accent font-semibold'
                    : 'text-text-primary hover:bg-accent-light'
                )}
              >
                Use live data
              </button>
              <button
                type="button"
                aria-pressed={isSnapshot}
                onClick={() => setDataSourceMode('snapshot')}
                className={cn(
                  'min-h-[38px] rounded-md px-3 py-1.5 text-xs font-medium transition-colors cursor-pointer',
                  isSnapshot
                    ? 'bg-accent-green text-on-accent font-semibold'
                    : 'text-text-primary hover:bg-accent-light'
                )}
              >
                Use Delhi snapshot
              </button>
            </div>
            <button
              type="button"
              onClick={requestGeolocation}
              disabled={geoStatus === 'requesting'}
              className="inline-flex items-center justify-center gap-1.5 min-h-[44px] rounded-lg border border-border-subtle bg-surface px-3.5 py-2 text-xs font-semibold text-text-primary hover:bg-accent-light transition-colors disabled:opacity-60 cursor-pointer"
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

        {geoError && !isSnapshot && <p className="text-xs font-medium text-risk-very-high">{geoError}</p>}

        <div>
          <label className="block text-[11px] font-medium text-text-secondary mb-1" htmlFor="preset-location-bar">
            {isSnapshot ? 'Delhi snapshot locations (or switch to live data)' : 'Approximate neighbourhood area or Delhi snapshot'}
          </label>
          <select
            id="preset-location-bar"
            value={location.id === 'custom' || location.id === 'geolocation' ? '' : location.id}
            onChange={(e) => {
              const val = e.target.value
              if (!val) return
              if (val === '__use_live__') {
                setDataSourceMode('live')
              } else {
                selectLocation(val)
              }
            }}
            className="w-full sm:max-w-sm min-h-[44px] rounded-lg border border-border-subtle bg-background px-3 py-2 text-xs text-text-primary focus:border-text-primary focus:outline-none"
          >
            <option value="" disabled>
              Select a location…
            </option>
            <option value="__use_live__">Use live data</option>
            {snapshotLocations.length > 0 && (
              <optgroup label="Use Delhi snapshot">
                {snapshotLocations.map((loc) => (
                  <option key={loc.id} value={loc.id}>
                    {loc.name} ({loc.district})
                  </option>
                ))}
              </optgroup>
            )}
            <optgroup label="Live preset areas">
              {locations.map((loc) => (
                <option key={loc.id} value={loc.id}>
                  {loc.name} ({loc.district})
                </option>
              ))}
            </optgroup>
          </select>
        </div>
      </CardContent>
    </Card>
  )
}

export default LocationBar
