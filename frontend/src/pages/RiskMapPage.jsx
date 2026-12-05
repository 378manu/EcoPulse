import { SectionTitle } from '@/components/common/SectionTitle'
import { LocationBar } from '@/components/common/LocationBar'
import { StaleDataBanner } from '@/components/common/SkeletonLoader'
import { SnapshotBanner, SnapshotBadge } from '@/components/common/SnapshotNotice'
import { EnvironmentalMap } from '@/components/maps/EnvironmentalMap'
import { useLocationContext } from '@/hooks/locationContext'
import { useMonitoringContext } from '@/hooks/monitoringContext'

export function RiskMapPage() {
  const { location, selectionVersion, dataSourceMode = 'live' } = useLocationContext()
  const { monitoring, loading, isStale, refresh } = useMonitoringContext()
  const isSnapshot = dataSourceMode === 'snapshot'
  const hasSnapshot = monitoring ? monitoring.has_snapshot !== false : true
  const snapshotCollectedAt = monitoring?.snapshot_collected_at || monitoring?.retrieved_at || null

  return (
    <div className="space-y-6">
      <SectionTitle
        title="Neighbourhood Environmental Risk Map"
        subtitle="Click any zone for air, heat, and stress risk details"
      />

      <LocationBar h3Index={monitoring?.h3_index} loading={loading} onRefresh={refresh} />

      <SnapshotBanner monitoring={monitoring} isSnapshotMode={isSnapshot} />

      {isSnapshot && (
        <div className="flex flex-wrap items-center gap-2">
          <SnapshotBadge
            collectedAt={snapshotCollectedAt}
            hasSnapshot={hasSnapshot}
            isSnapshotMode={true}
          />
        </div>
      )}

      {!isSnapshot && isStale && <StaleDataBanner timestamp={monitoring?.retrieved_at} />}

      <EnvironmentalMap
        center={[location.lat, location.lng]}
        latitude={location.lat}
        longitude={location.lng}
        kRing={isSnapshot ? 3 : 2}
        zoom={12}
        height={560}
        snapshotMode={isSnapshot}
        snapshotCollectedAt={snapshotCollectedAt}
        recenterKey={`risk-map-${selectionVersion}-${dataSourceMode}-${location.lat}-${location.lng}`}
        className="w-full"
      />
    </div>
  )
}

export default RiskMapPage
