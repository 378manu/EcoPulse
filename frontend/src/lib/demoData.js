/**
 * Demonstration data for EcoPulse Phase 1 frontend prototype.
 *
 * All values below are clearly labelled demonstration data. They do not
 * represent live environmental measurements and must never be presented as
 * actual sensor readings. Replace these with real API responses once backend
 * integration is implemented.
 */

export const DEMO_SOURCE_LABEL = 'Demonstration data — not live measurements';
export const DEMO_SOURCE_NOTE =
  'Values shown are placeholder demonstration data for the Phase 1 frontend ' +
  'prototype and do not reflect live environmental measurements.';

export const DEMO_LOCATIONS = [
  { id: 'montrose', name: 'Montrose', district: 'Northern', lat: 55.9533, lng: -3.1883, aqi: 42 },
  { id: 'west-end', name: 'West End', district: 'Central', lat: 55.9480, lng: -3.2050, aqi: 58 },
  { id: 'st-giles', name: "St. Giles' District", district: 'Central', lat: 55.9486, lng: -3.1900, aqi: 67 },
  { id: 'the-meadows', name: 'The Meadows', district: 'Southern', lat: 55.9395, lng: -3.1870, aqi: 31 },
  { id: 'leith', name: 'Leith', district: 'North', lat: 55.9776, lng: -3.1770, aqi: 51 },
];

export const DEMO_LOCATION = DEMO_LOCATIONS[0];

export const DEMO_ENVIRONMENT = {
  location: DEMO_LOCATION,
  airQualityIndex: 42,
  airQualityCategory: 'Good',
  temperature: 14.2,
  temperatureUnit: '°C',
  feelsLike: 13.6,
  humidity: 68,
  pressure: 1016,
  windSpeed: 9.2,
  windUnit: 'km/h',
  greenCoverage: 41,
  compoundStressIndex: 34,
  compoundStressIndexLabel: 'Moderate',
  riskLevel: 'Low',
  riskTrend: 'improving',
  updatedAt: new Date(Date.now() - 6 * 60 * 60 * 1000).toISOString(),
};

export const DEMO_AIR_QUALITY_TREND = [
  { time: '00:00', aqi: 48 },
  { time: '04:00', aqi: 44 },
  { time: '08:00', aqi: 52 },
  { time: '12:00', aqi: 41 },
  { time: '16:00', aqi: 38 },
  { time: '20:00', aqi: 36 },
  { time: '00:00', aqi: 42 },
];

export const DEMO_TEMPERATURE_TREND = [
  { time: '00:00', temp: 11.8 },
  { time: '04:00', temp: 10.9 },
  { time: '08:00', temp: 12.4 },
  { time: '12:00', temp: 14.7 },
  { time: '16:00', temp: 15.2 },
  { time: '20:00', temp: 13.1 },
  { time: '00:00', temp: 11.6 },
];

export const DEMO_HEAT_STRESS = [
  { hour: '06', stress: 6, label: 'Comfortable' },
  { hour: '09', stress: 14, label: 'Comfortable' },
  { hour: '12', stress: 29, label: 'Moderate' },
  { hour: '15', stress: 37, label: 'Moderate' },
  { hour: '18', stress: 24, label: 'Comfortable' },
  { hour: '21', stress: 11, label: 'Comfortable' },
];

export const DEMO_RISK_COMPARISON = [
  { domain: 'Air Quality', score: 34, label: 'Low' },
  { domain: 'Thermal Stress', score: 41, label: 'Moderate' },
  { domain: 'Noise', score: 28, label: 'Low' },
  { domain: 'Green Coverage', score: 61, label: 'Moderate' },
  { domain: 'Runoff', score: 49, label: 'Moderate' },
];

export const DEMO_POLLUTANTS = [
  { name: 'PM2.5', value: 9, unit: 'µg/m³', limit: 25, status: 'Within guideline' },
  { name: 'PM10', value: 16, unit: 'µg/m³', limit: 50, status: 'Within guideline' },
  { name: 'NO₂', value: 21, unit: 'µg/m³', limit: 40, status: 'Within guideline' },
  { name: 'O₃', value: 68, unit: 'µg/m³', limit: 100, status: 'Within guideline' },
  { name: 'SO₂', value: 4, unit: 'µg/m³', limit: 20, status: 'Within guideline' },
];

export const DEMO_ALERTS = [
  {
    id: 'alt-1',
    title: 'Moderate pollen levels',
    location: 'Montrose',
    severity: 'moderate',
    category: 'Air Quality',
    time: '2 h ago',
    sample: true,
  },
  {
    id: 'alt-2',
    title: 'Night-time heat retention',
    location: 'West End',
    severity: 'low',
    category: 'Heat & Climate',
    time: '5 h ago',
    sample: true,
  },
  {
    id: 'alt-3',
    title: 'Traffic-related NO₂ spike',
    location: "St. Giles' District",
    severity: 'moderate',
    category: 'Air Quality',
    time: '1 day ago',
    sample: true,
  },
];

export const DEMO_RECOMMENDATIONS = [
  {
    id: 'rec-1',
    title: 'Ventilate during early morning',
    body: 'Outdoor air quality is best between 04:00 and 08:00 today.',
    icon: 'wind',
    category: 'Air Quality',
  },
  {
    id: 'rec-2',
    title: 'Plan outdoor activity before noon',
    body: 'Heat stress is projected to remain comfortable through midday.',
    icon: 'sun',
    category: 'Heat & Climate',
  },
  {
    id: 'rec-3',
    title: 'Visit The Meadows for greenspace',
    body: 'Tree canopy cover is highest in this neighbourhood.',
    icon: 'tree-pine',
    category: 'Green Space',
  },
];

export const DEMO_REPORTS = [
  {
    id: 'rep-1',
    title: 'Strong odour near industrial estate',
    category: 'Air Quality',
    status: 'reviewed',
    location: 'Leith',
    reportedAt: '2 days ago',
    sample: true,
  },
  {
    id: 'rep-2',
    title: 'Blocked storm drain after rainfall',
    category: 'Water & Runoff',
    status: 'open',
    location: 'West End',
    reportedAt: '1 day ago',
    sample: true,
  },
  {
    id: 'rep-3',
    title: 'Unusual heat pocket in car park',
    category: 'Heat & Climate',
    status: 'open',
    location: 'St. Giles\' District',
    reportedAt: '6 h ago',
    sample: true,
  },
];

export const DEMO_ANALYTICS = {
  totalMonitoringPoints: 12,
  activeAlerts: 3,
  averageAQI: 48,
  greenSpacePercent: 38,
  highRiskZones: 0,
};

export function riskColor(level) {
  switch (String(level).toLowerCase()) {
    case 'low': return 'text-emerald-soft border-emerald-subtle bg-emerald-subtle';
    case 'moderate': return 'text-amber border-amber-soft bg-amber-soft';
    case 'high': return 'text-rose border-rose-soft bg-rose-soft';
    case 'severe': return 'text-rose border-rose-soft bg-rose-soft';
    default: return 'text-muted border-surface-3 bg-surface-3';
  }
}

export function aqiCategory(aqi) {
  if (aqi <= 50) return { label: 'Good', color: 'text-emerald-soft border-emerald-subtle bg-emerald-subtle' };
  if (aqi <= 100) return { label: 'Moderate', color: 'text-amber border-amber-soft bg-amber-soft' };
  if (aqi <= 150) return { label: 'Unhealthy for sensitive groups', color: 'text-amber border-amber-soft bg-amber-soft' };
  if (aqi <= 200) return { label: 'Unhealthy', color: 'text-rose border-rose-soft bg-rose-soft' };
  if (aqi <= 300) return { label: 'Very unhealthy', color: 'text-rose border-rose-soft bg-rose-soft' };
  return { label: 'Hazardous', color: 'text-rose border-rose-soft bg-rose-soft' };
}

export function csiLabel(csi) {
  if (csi <= 25) return 'Low';
  if (csi <= 50) return 'Moderate';
  if (csi <= 75) return 'High';
  return 'Severe';
}

export function formatAgo(iso) {
  const ms = Date.now() - new Date(iso).getTime();
  const mins = Math.floor(ms / 60000);
  if (mins < 60) return `${mins} min ago`;
  const hours = Math.floor(mins / 60);
  if (hours < 24) return `${hours} h ago`;
  const days = Math.floor(hours / 24);
  return `${days} day${days > 1 ? 's' : ''} ago`;
}
