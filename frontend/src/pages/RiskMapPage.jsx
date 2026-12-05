import { SectionTitle } from '@/components/common/SectionTitle'
import { LocationBar } from '@/components/common/LocationBar'
import { StaleDataBanner } from '@/components/common/SkeletonLoader'
import { EnvironmentalMap } from '@/components/maps/EnvironmentalMap'
import { useLocationContext } from '@/hooks/locationContext'
import { useMonitoringContext } from '@/hooks/monitoringContext'

export function RiskMapPage() {
  const { location, selectionVersion } = useLocationContext()
  const { monitoring, loading, isStale, refresh } = useMonitoringContext()

  return (
    <div className="space-y-6">
      <SectionTitle
        title="Neighbourhood Environmental Risk Map (H3)"
        subtitle="Feature 3 · Resolution 7 H3 hexagons · Click any cell for values, sources, timestamps, and missing reasons"
      />

      <LocationBar h3Index={monitoring?.h3_index} loading={loading} onRefresh={refresh} />

      {isStale && <StaleDataBanner timestamp={monitoring?.retrieved_at} />}

      <EnvironmentalMap
        center={[location.lat, location.lng]}
        latitude={location.lat}
        longitude={location.lng}
        kRing={2}
        zoom={12}
        height={560}
        recenterKey={`risk-map-${selectionVersion}-${location.lat}-${location.lng}`}
        className="w-full"
      />
    </div>
  )
}

export default RiskMapPage
