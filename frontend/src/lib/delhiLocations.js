/**
 * Configured Delhi / NCR-edge snapshot points matching backend/app/data/delhi_locations.json.
 * Contains coordinates and labels only — never environmental readings.
 */

export const DELHI_SNAPSHOT_LOCATIONS = [
  {
    id: 'delhi_connaught_place',
    name: 'Connaught Place',
    district: 'New Delhi',
    lat: 28.6327,
    lng: 77.2197,
    verified: true,
  },
  {
    id: 'delhi_dwarka',
    name: 'Dwarka',
    district: 'South West Delhi',
    lat: 28.5845,
    lng: 77.0491,
    verified: true,
  },
  {
    id: 'delhi_rohini',
    name: 'Rohini',
    district: 'North West Delhi',
    lat: 28.7383,
    lng: 77.0822,
    verified: true,
  },
  {
    id: 'delhi_okhla',
    name: 'Okhla',
    district: 'South East Delhi',
    lat: 28.5344,
    lng: 77.2778,
    verified: true,
  },
  {
    id: 'delhi_noida_sector_62',
    name: 'Noida edge (Sector 62)',
    district: 'Noida / Delhi NCR edge',
    lat: 28.62,
    lng: 77.37,
    verified: false,
    coordinateStatus: 'Needs check',
  },
  {
    id: 'delhi_karol_bagh',
    name: 'Karol Bagh',
    district: 'Central Delhi',
    lat: 28.6629,
    lng: 77.21,
    verified: true,
  },
  {
    id: 'delhi_lajpat_nagar',
    name: 'Lajpat Nagar',
    district: 'South Delhi',
    lat: 28.568,
    lng: 77.2416,
    verified: true,
  },
  {
    id: 'delhi_narela',
    name: 'Narela',
    district: 'North Delhi',
    lat: 28.85,
    lng: 77.1,
    verified: false,
    coordinateStatus: 'Needs check',
  },
]

export function formatUtcDate(iso) {
  if (!iso) return 'Not available'
  const dt = new Date(iso)
  if (Number.isNaN(dt.getTime())) return String(iso)
  const year = dt.getUTCFullYear()
  const month = String(dt.getUTCMonth() + 1).padStart(2, '0')
  const day = String(dt.getUTCDate()).padStart(2, '0')
  return `${year}-${month}-${day} UTC`
}

export function formatUtcDateTime(iso) {
  if (!iso) return 'Not available'
  const dt = new Date(iso)
  if (Number.isNaN(dt.getTime())) return String(iso)
  const year = dt.getUTCFullYear()
  const month = String(dt.getUTCMonth() + 1).padStart(2, '0')
  const day = String(dt.getUTCDate()).padStart(2, '0')
  const hours = String(dt.getUTCHours()).padStart(2, '0')
  const mins = String(dt.getUTCMinutes()).padStart(2, '0')
  return `${year}-${month}-${day} ${hours}:${mins} UTC`
}
