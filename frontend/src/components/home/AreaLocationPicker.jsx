import { useState } from 'react'
import { MapContainer, TileLayer, Marker, useMapEvents } from 'react-leaflet'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { MapPin, Search, Map as MapIcon } from 'lucide-react'
import { PRESET_LOCATIONS } from '@/lib/presetLocations'
import { resolveExactLocation, searchCityOrPlace } from '@/lib/locationLookup'

const DEFAULT_PIN_CENTER = [12.9716, 77.5946]

function ClickableMap({ center, onSelectPoint }) {
  const [picked, setPicked] = useState(center || DEFAULT_PIN_CENTER)

  useMapEvents({
    click(e) {
      const next = [e.latlng.lat, e.latlng.lng]
      setPicked(next)
      onSelectPoint(e.latlng.lat, e.latlng.lng)
    },
  })

  const pinIcon = L.divIcon({
    className: '',
    html: '<span style="display:block;width:16px;height:16px;border-radius:9999px;background:#405B38;border:2px solid #FEFDF7;box-shadow:0 1px 4px rgba(0,0,0,0.4);"></span>',
    iconSize: [16, 16],
    iconAnchor: [8, 8],
  })

  return (
    <>
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <Marker position={picked} icon={pinIcon} />
    </>
  )
}

export function AreaLocationPicker({
  deniedMessage = null,
  currentLocation = null,
  onSelectLocation,
  onCancel,
}) {
  const [query, setQuery] = useState('')
  const [searching, setSearching] = useState(false)
  const [searchError, setSearchError] = useState(null)
  const [mapOpen, setMapOpen] = useState(false)

  const handleSearch = async (e) => {
    e.preventDefault()
    if (!query.trim()) {
      setSearchError('Please type a city or neighbourhood name.')
      return
    }
    setSearching(true)
    setSearchError(null)
    const found = await searchCityOrPlace(query)
    setSearching(false)
    if (!found) {
      setSearchError('We could not find that place. Try another city or pick a neighbourhood below.')
      return
    }
    onSelectLocation(found.lat, found.lng, {
      name: found.name,
      district: found.district,
      exactAddress: found.exactAddress,
      source: 'manual',
    })
  }

  const handleMapClick = async (lat, lng) => {
    const resolved = await resolveExactLocation(lat, lng)
    onSelectLocation(lat, lng, {
      name: resolved?.name || 'Map spot',
      district: resolved?.district || `${lat.toFixed(2)}, ${lng.toFixed(2)}`,
      exactAddress: resolved?.exactAddress || `${lat.toFixed(4)}, ${lng.toFixed(4)}`,
      source: 'manual',
    })
  }

  const mapCenter =
    currentLocation?.lat != null && currentLocation?.lng != null
      ? [currentLocation.lat, currentLocation.lng]
      : DEFAULT_PIN_CENTER

  return (
    <div className="rounded-xl border border-border-subtle bg-surface p-5 space-y-4 shadow-card">
      {deniedMessage && (
        <p className="text-base text-text-primary leading-relaxed font-medium">
          {deniedMessage}
        </p>
      )}

      <form onSubmit={handleSearch} className="flex flex-col sm:flex-row gap-3">
        <label htmlFor="area-city-search" className="sr-only">
          Type a city or neighbourhood
        </label>
        <input
          id="area-city-search"
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Type a city or neighbourhood (e.g. Indiranagar, Bengaluru)"
          className="flex-1 min-h-[44px] rounded-lg border border-border-subtle bg-background px-3.5 py-2 text-base text-text-primary focus:border-text-primary focus:outline-none"
        />
        <button
          type="submit"
          disabled={searching}
          className="inline-flex items-center justify-center gap-2 min-h-[44px] w-full sm:w-auto rounded-lg bg-accent-green px-5 py-2 text-base font-semibold text-on-accent hover:opacity-90 transition-opacity disabled:opacity-60 cursor-pointer"
        >
          <Search className="w-4 h-4" />
          {searching ? 'Finding…' : 'Check this area'}
        </button>
      </form>

      {searchError && (
        <p className="text-sm font-medium text-risk-very-high" role="alert">
          {searchError}
        </p>
      )}

      <div className="space-y-2">
        <p className="text-sm text-text-secondary font-medium">Or choose a quick neighbourhood:</p>
        <div className="flex flex-wrap gap-2">
          {PRESET_LOCATIONS.slice(0, 6).map((preset) => (
            <button
              key={preset.id}
              type="button"
              onClick={() =>
                onSelectLocation(preset.lat, preset.lng, {
                  id: preset.id,
                  name: preset.name,
                  district: preset.district,
                  exactAddress: `${preset.name}, ${preset.district}`,
                  source: 'preset',
                })
              }
              className="inline-flex items-center gap-1.5 min-h-[44px] rounded-lg border border-border-subtle bg-background px-3 py-2 text-sm font-medium text-text-primary hover:bg-accent-light transition-colors cursor-pointer"
            >
              <MapPin className="w-3.5 h-3.5 shrink-0" />
              {preset.name}
            </button>
          ))}
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
        <button
          type="button"
          onClick={() => setMapOpen((prev) => !prev)}
          className="inline-flex items-center justify-center gap-2 min-h-[44px] rounded-lg border border-text-primary bg-transparent px-4 py-2 text-sm font-medium text-text-primary hover:bg-accent-light transition-colors cursor-pointer"
        >
          <MapIcon className="w-4 h-4" />
          {mapOpen ? 'Hide map picker' : 'Pick a point on the map'}
        </button>

        {onCancel && (
          <button
            type="button"
            onClick={onCancel}
            className="min-h-[44px] rounded-lg border border-border-subtle bg-transparent px-4 py-2 text-sm font-medium text-text-secondary hover:text-text-primary cursor-pointer"
          >
            Close
          </button>
        )}
      </div>

      {mapOpen && typeof window !== 'undefined' && typeof document !== 'undefined' && (
        <div className="space-y-2">
          <p className="text-sm text-text-secondary">
            Click anywhere on the map to check air and weather at that spot.
          </p>
          <div className="h-60 w-full overflow-hidden rounded-xl border border-border-subtle">
            <MapContainer center={mapCenter} zoom={12} className="h-full w-full">
              <ClickableMap center={mapCenter} onSelectPoint={handleMapClick} />
            </MapContainer>
          </div>
        </div>
      )}
    </div>
  )
}

export default AreaLocationPicker
