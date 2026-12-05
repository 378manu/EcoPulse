import { SectionTitle } from '@/components/common/SectionTitle'
import { LocationBar } from '@/components/common/LocationBar'
import { useMonitoringContext } from '@/hooks/monitoringContext'

export function MonitoringPage() {
  const { monitoring, loading, refresh } = useMonitoringContext()
  return (
    <div className="space-y-6">
      <SectionTitle
        title="Location Monitoring"
        subtitle="Feature 1 · Current weather and model-based air quality"
      />
      <LocationBar h3Index={monitoring?.h3_index} loading={loading} onRefresh={refresh} />
    </div>
  )
}

export default MonitoringPage
