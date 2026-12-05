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
  return bestDistSq < 0.0004 ? closest : null
}

function uniqueNonEmpty(items) {
  const seen = new Set()
  const out = []
  for (const item of items) {
    const clean = typeof item === 'string' ? item.trim() : ''
    if (clean && !seen.has(clean.toLowerCase())) {
      seen.add(clean.toLowerCase())
      out.push(clean)
    }
  }
  return out
}

async function fetchJsonWithTimeout(url, timeoutMs = 5000) {
  const controller = typeof AbortController !== 'undefined' ? new AbortController() : null
  const timer = controller ? setTimeout(() => controller.abort(), timeoutMs) : null
  try {
    const resp = await fetch(url, controller ? { signal: controller.signal } : undefined)
    if (!resp.ok) return null
    return await resp.json()
  } catch {
    return null
  } finally {
    if (timer) clearTimeout(timer)
  }
}

async function resolveExactLocation(lat, lng) {
  const nominatimUrl = `https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=${encodeURIComponent(
    lat
  )}&lon=${encodeURIComponent(lng)}&zoom=18&addressdetails=1`
  const nomData = await fetchJsonWithTimeout(nominatimUrl, 5000)
  if (nomData?.address) {
    const addr = nomData.address
    const street = [
      addr.house_number,
      addr.road || addr.pedestrian || addr.residential || addr.footway,
    ]
      .filter(Boolean)
      .join(' ')
    const locality =
      addr.neighbourhood ||
      addr.quarter ||
      addr.suburb ||
      addr.hamlet ||
      addr.village ||
      addr.town ||
      addr.city_district ||
      ''
    const city = addr.city || addr.town || addr.county || addr.state_district || ''
    const statePostcode = [addr.state, addr.postcode].filter(Boolean).join(' ')
    const exactParts = uniqueNonEmpty([
      addr.amenity || addr.building,
      street,
      locality,
      city,
      statePostcode,
    ])
    const exactAddress = exactParts.join(', ') || nomData.display_name || ''
    const name = locality || street || city || 'Current Location'
    const districtParts = uniqueNonEmpty([city !== name ? city : '', addr.state])
    if (exactAddress) {
      return {
        name,
        district: districtParts.join(', ') || 'Detected location',
        exactAddress,
      }
    }
  }

  const bdcUrl = `https://api.bigdatacloud.net/data/reverse-geocode-client?latitude=${encodeURIComponent(
    lat
  )}&longitude=${encodeURIComponent(lng)}&localityLanguage=en`
  const bdcData = await fetchJsonWithTimeout(bdcUrl, 4000)
  if (bdcData) {
    const admin = [...(bdcData.localityInfo?.administrative || [])]
      .filter((item) => item?.name && item.adminLevel && item.adminLevel > 2)
      .sort((a, b) => (b.order || 0) - (a.order || 0))
    const detailedParts = uniqueNonEmpty([
      admin[0]?.name,
      admin[1]?.name,
      bdcData.locality,
      bdcData.city,
      bdcData.principalSubdivision,
    ])
    const exactAddress = detailedParts.join(', ')
    const name = bdcData.locality || admin[0]?.name || bdcData.city || 'Current Location'
    const districtParts = uniqueNonEmpty([
      bdcData.city && bdcData.city !== name ? bdcData.city : '',
      bdcData.principalSubdivision,
    ])
    if (exactAddress) {
      return {
        name,
        district: districtParts.join(', ') || 'Detected location',
        exactAddress,
      }
    }
  }

  const nearest = findNearestPreset(lat, lng)
  if (nearest) {
    return {
      name: nearest.name,
      district: nearest.district,
      exactAddress: `${nearest.name}, ${nearest.district}`,
    }
  }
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
          name: nearest ? nearest.name : 'Detecting exact location…',
          district: nearest ? nearest.district : 'Resolving address',
          exactAddress: nearest ? `${nearest.name}, ${nearest.district}` : null,
          lat,
          lng,
          source: 'geolocation',
        })
        setGeoStatus('granted')
        setGeoError(null)
        setSelectionVersion((v) => v + 1)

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
            name: `${lat.toFixed(5)}, ${lng.toFixed(5)}`,
            district: 'Detected coordinates',
            exactAddress: `${lat.toFixed(5)}, ${lng.toFixed(5)}`,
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
      { enableHighAccuracy: true, timeout: 12000, maximumAge: 0 }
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
