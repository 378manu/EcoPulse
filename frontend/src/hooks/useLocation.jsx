import { useState, useMemo, useCallback } from 'react'
import { PRESET_LOCATIONS } from '@/lib/presetLocations'
import { LocationContext } from '@/hooks/locationContext'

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
      district: `${parsedLat.toFixed(4)}, ${parsedLng.toFixed(4)}`,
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
      (pos) => {
        const lat = Number(pos.coords.latitude.toFixed(5))
        const lng = Number(pos.coords.longitude.toFixed(5))
        setCustomLocation({
          id: 'geolocation',
          name: 'My Location',
          district: `${lat.toFixed(4)}, ${lng.toFixed(4)}`,
          lat,
          lng,
          source: 'geolocation',
        })
        setGeoStatus('granted')
        setGeoError(null)
        setSelectionVersion((v) => v + 1)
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
