import { useState, useMemo, useCallback } from 'react'
import { PRESET_LOCATIONS } from '@/lib/presetLocations'
import { LocationContext } from '@/hooks/locationContext'

function findNearestPreset(lat, lng) {
  let closest = null
  let bestDistSq = Infinity
  for (const preset of PRESET_LOCATIONS) {
    const dLat = preset.lat - lat
    const dLng = preset.lng - lng
    const distSq = dLat * dLat + dLng * dLng
    if (distSq < bestDistSq) {
      bestDistSq = distSq
      closest = preset
    }
  }
  return bestDistSq < 0.25 ? closest : null
}

async function resolveAreaName(lat, lng) {
  try {
    const url = `https://api.bigdatacloud.net/data/reverse-geocode-client?latitude=${encodeURIComponent(
      lat
    )}&longitude=${encodeURIComponent(lng)}&localityLanguage=en`
    const controller = typeof AbortController !== 'undefined' ? new AbortController() : null
    const timer = controller ? setTimeout(() => controller.abort(), 4000) : null
    try {
      const resp = await fetch(url, controller ? { signal: controller.signal } : undefined)
      if (!resp.ok) return null
      const data = await resp.json()
      const area = data.locality || data.city || data.principalSubdivision || ''
      const city =
        data.city && data.city !== area
          ? data.city
          : data.principalSubdivision && data.principalSubdivision !== area
            ? data.principalSubdivision
            : ''
      if (area) return { name: area, district: city || 'Detected area' }
    } finally {
      if (timer) clearTimeout(timer)
    }
  } catch {
    // Offline or blocked; fall back to preset proximity
  }
  const nearest = findNearestPreset(lat, lng)
  if (nearest) return { name: nearest.name, district: nearest.district }
  return null
}

export function LocationProvider({ children }) {
  const [selectedId, setSelectedId] = useState(PRESET_LOCATIONS[0].id)
  const [customLocation, setCustomLocation] = useState(null)
  const [selectionVersion, setSelectionVersion] = useState(0)
  const [geoStatus, setGeoStatus] = useState('idle') // idle | requesting | granted | denied | unavailable
  const [geoError, setGeoError] = useState(null)

  const selectLocation = useCallback((id) => {
    setCustomLocation(null)
    setSelectedId(id)
    setSelectionVersion((v) => v + 1)
  }, [])

  const setManualCoordinates = useCallback((lat, lng, label = 'Custom coordinates') => {
    const parsedLat = Number(lat)
    const parsedLng = Number(lng)
    if (
      !Number.isFinite(parsedLat) ||
      !Number.isFinite(parsedLng) ||
      parsedLat < -90 ||
      parsedLat > 90 ||
      parsedLng < -180 ||
      parsedLng > 180
    ) {
      return false
    }
    setCustomLocation({
      id: 'custom',
      name: label,
      district: 'Approximate area',
      lat: parsedLat,
      lng: parsedLng,
      source: 'manual',
    })
    setSelectionVersion((v) => v + 1)
    return true
  }, [])

  const requestGeolocation = useCallback(() => {
    if (typeof navigator === 'undefined' || !navigator.geolocation) {
      setGeoStatus('unavailable')
      setGeoError('Browser geolocation is unavailable. Please select a location manually.')
      return
    }
    setGeoStatus('requesting')
    setGeoError(null)
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        const lat = Number(pos.coords.latitude.toFixed(5))
        const lng = Number(pos.coords.longitude.toFixed(5))
        const nearest = findNearestPreset(lat, lng)
        setCustomLocation({
          id: 'geolocation',
          name: nearest ? nearest.name : 'Detecting area…',
          district: nearest ? nearest.district : 'Locating city',
          lat,
          lng,
          source: 'geolocation',
        })
        setGeoStatus('granted')
        setGeoError(null)
        setSelectionVersion((v) => v + 1)

        const resolved = await resolveAreaName(lat, lng)
        if (resolved) {
          setCustomLocation({
            id: 'geolocation',
            name: resolved.name,
            district: resolved.district,
            lat,
            lng,
            source: 'geolocation',
          })
        } else if (!nearest) {
          setCustomLocation({
            id: 'geolocation',
            name: 'Current Area',
            district: 'Detected location',
            lat,
            lng,
            source: 'geolocation',
          })
        }
      },
      (err) => {
        const denied = err?.code === 1
        setGeoStatus(denied ? 'denied' : 'unavailable')
        setGeoError(
          denied
            ? 'Location access was denied. Choose a preset neighbourhood or enter coordinates manually.'
            : 'Unable to detect browser location. Choose a location manually.'
        )
      },
      { enableHighAccuracy: false, timeout: 8000, maximumAge: 60000 }
    )
  }, [])

  const location = useMemo(() => {
    if (customLocation) return customLocation
    return PRESET_LOCATIONS.find((l) => l.id === selectedId) || PRESET_LOCATIONS[0]
  }, [customLocation, selectedId])

  return (
    <LocationContext.Provider
      value={{
        location,
        locations: PRESET_LOCATIONS,
        selectLocation,
        setManualCoordinates,
        requestGeolocation,
        geoStatus,
        geoError,
        selectionVersion,
      }}
    >
      {children}
    </LocationContext.Provider>
  )
}
