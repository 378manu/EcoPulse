import { PRESET_LOCATIONS } from '@/lib/presetLocations'

export function findNearestPreset(lat, lng) {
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

export async function resolveExactLocation(lat, lng) {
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

export async function searchCityOrPlace(query) {
  const clean = typeof query === 'string' ? query.trim() : ''
  if (!clean) return null

  const lower = clean.toLowerCase()
  const presetMatch = PRESET_LOCATIONS.find(
    (p) => p.name.toLowerCase().includes(lower) || p.district.toLowerCase().includes(lower)
  )

  const searchUrl = `https://nominatim.openstreetmap.org/search?format=jsonv2&q=${encodeURIComponent(
    clean
  )}&limit=1&addressdetails=1`
  const results = await fetchJsonWithTimeout(searchUrl, 5000)
  if (Array.isArray(results) && results.length > 0) {
    const first = results[0]
    const lat = Number(first.lat)
    const lng = Number(first.lon)
    if (Number.isFinite(lat) && Number.isFinite(lng)) {
      const addr = first.address || {}
      const shortName =
        addr.neighbourhood ||
        addr.suburb ||
        addr.city ||
        addr.town ||
        addr.village ||
        first.name ||
        clean
      const district = [addr.city !== shortName ? addr.city : '', addr.state]
        .filter(Boolean)
        .join(', ')
      return {
        name: shortName,
        district: district || 'Selected location',
        exactAddress: first.display_name || shortName,
        lat,
        lng,
      }
    }
  }

  if (presetMatch) {
    return {
      name: presetMatch.name,
      district: presetMatch.district,
      exactAddress: `${presetMatch.name}, ${presetMatch.district}`,
      lat: presetMatch.lat,
      lng: presetMatch.lng,
    }
  }

  return null
}
