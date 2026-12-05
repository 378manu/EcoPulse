import { useState, useMemo, useCallback } from 'react'
import { PRESET_LOCATIONS } from '@/lib/presetLocations'
import { DELHI_SNAPSHOT_LOCATIONS } from '@/lib/delhiLocations'
import { LocationContext } from '@/hooks/locationContext'
import { findNearestPreset, resolveExactLocation } from '@/lib/locationLookup'

export function LocationProvider({ children }) {
  const [selectedId, setSelectedId] = useState(PRESET_LOCATIONS[0].id)
  const [customLocation, setCustomLocation] = useState(null)
  const [dataSourceMode, setDataSourceModeState] = useState('live') // 'live' | 'snapshot'
  const [selectionVersion, setSelectionVersion] = useState(0)
  const [geoStatus, setGeoStatus] = useState('idle') // idle | requesting | granted | denied | unavailable
  const [geoError, setGeoError] = useState(null)

  const selectLocation = useCallback((id) => {
    const isDelhiPoint = DELHI_SNAPSHOT_LOCATIONS.some((l) => l.id === id)
    setCustomLocation(null)
    setSelectedId(id)
    setDataSourceModeState(isDelhiPoint ? 'snapshot' : 'live')
    setSelectionVersion((v) => v + 1)
  }, [])

  const selectSnapshotLocation = useCallback((id) => {
    const target =
      DELHI_SNAPSHOT_LOCATIONS.find((l) => l.id === id) || DELHI_SNAPSHOT_LOCATIONS[0]
    setCustomLocation(null)
    setSelectedId(target.id)
    setDataSourceModeState('snapshot')
    setSelectionVersion((v) => v + 1)
  }, [])

  const setDataSourceMode = useCallback(
    (mode) => {
      if (mode === 'snapshot') {
        setDataSourceModeState('snapshot')
        setCustomLocation(null)
        if (!DELHI_SNAPSHOT_LOCATIONS.some((l) => l.id === selectedId)) {
          setSelectedId(DELHI_SNAPSHOT_LOCATIONS[0].id)
        }
        setSelectionVersion((v) => v + 1)
      } else {
        setDataSourceModeState('live')
        if (DELHI_SNAPSHOT_LOCATIONS.some((l) => l.id === selectedId)) {
          setSelectedId(PRESET_LOCATIONS[0].id)
        }
        setSelectionVersion((v) => v + 1)
      }
    },
    [selectedId]
  )

  const setManualCoordinates = useCallback((lat, lng, label = 'Custom location', extra = {}) => {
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
      district: extra.district || 'Selected area',
      exactAddress: extra.exactAddress || null,
      lat: parsedLat,
      lng: parsedLng,
      source: extra.source || 'manual',
    })
    setGeoStatus('idle')
    setGeoError(null)
    setSelectionVersion((v) => v + 1)
    return true
  }, [])

  const requestGeolocation = useCallback(() => {
    if (typeof navigator === 'undefined' || !navigator.geolocation) {
      const msg = 'Location is not available in this browser. Type a city or choose an area below.'
      setGeoStatus('unavailable')
      setGeoError(msg)
      return Promise.resolve({ ok: false, denied: true, message: msg })
    }
    setGeoStatus('requesting')
    setGeoError(null)
    return new Promise((resolve) => {
      navigator.geolocation.getCurrentPosition(
        async (pos) => {
          const lat = Number(pos.coords.latitude.toFixed(5))
          const lng = Number(pos.coords.longitude.toFixed(5))
          const nearest = findNearestPreset(lat, lng)
          const initialLoc = {
            id: 'geolocation',
            name: nearest ? nearest.name : 'Detecting exact location…',
            district: nearest ? nearest.district : 'Resolving address',
            exactAddress: nearest ? `${nearest.name}, ${nearest.district}` : null,
            lat,
            lng,
            source: 'geolocation',
          }
          setCustomLocation(initialLoc)
          setGeoStatus('granted')
          setGeoError(null)
          setSelectionVersion((v) => v + 1)

          resolve({ ok: true, location: initialLoc })

          const resolved = await resolveExactLocation(lat, lng)
          if (resolved) {
            setCustomLocation({
              id: 'geolocation',
              name: resolved.name,
              district: resolved.district,
              exactAddress: resolved.exactAddress,
              lat,
              lng,
              source: 'geolocation',
            })
          } else if (!nearest) {
            setCustomLocation({
              id: 'geolocation',
              name: `${lat.toFixed(2)}, ${lng.toFixed(2)}`,
              district: 'Detected coordinates',
              exactAddress: `${lat.toFixed(4)}, ${lng.toFixed(4)}`,
              lat,
              lng,
              source: 'geolocation',
            })
          }
        },
        (err) => {
          const denied = err?.code === 1
          const msg = denied
            ? 'Location access was refused. Type your city or pick a point on the map.'
            : 'We could not detect your location automatically. Type your city or pick a point on the map.'
          setGeoStatus(denied ? 'denied' : 'unavailable')
          setGeoError(msg)
          resolve({ ok: false, denied, message: msg })
        },
        { enableHighAccuracy: true, timeout: 12000, maximumAge: 0 }
      )
    })
  }, [])

  const location = useMemo(() => {
    if (customLocation) return customLocation
    return (
      DELHI_SNAPSHOT_LOCATIONS.find((l) => l.id === selectedId) ||
      PRESET_LOCATIONS.find((l) => l.id === selectedId) ||
      PRESET_LOCATIONS[0]
    )
  }, [customLocation, selectedId])

  return (
    <LocationContext.Provider
      value={{
        location,
        locations: PRESET_LOCATIONS,
        snapshotLocations: DELHI_SNAPSHOT_LOCATIONS,
        dataSourceMode,
        setDataSourceMode,
        selectLocation,
        selectSnapshotLocation,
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
