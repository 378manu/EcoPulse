import { Box, Copy, Network } from 'lucide-react'
import { SectionTitle } from '@/components/common/SectionTitle'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/common/Card'

export function DigitalTwinPage() {
  return (
    <div className="space-y-6">
      <SectionTitle
        title="Environmental Digital Twin"
        subtitle="A virtual replica of the neighbourhood for scenario exploration"
      />

      <Card padded borderGradient>
        <CardHeader className="flex flex-col gap-3">
          <CardTitle>Digital Twin — Phase 2</CardTitle>
          <p className="text-sm text-muted">
            The digital twin will combine live sensor data, H3 hexagonal risk modelling and
            simulation tools so citizens and city planners can explore intervention scenarios before
            they are deployed.
          </p>
        </CardHeader>
        <CardContent className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <div className="flex flex-col items-center gap-3 rounded-xl border border-border-soft bg-surface-2 p-4 text-center">
            <Box className="w-8 h-8 text-muted-soft" />
            <p className="text-xs font-medium text-mist">3D neighbourhood model</p>
            <p className="text-[10px] text-muted-soft">Planned — no data rendered yet</p>
          </div>
          <div className="flex flex-col items-center gap-3 rounded-xl border border-border-soft bg-surface-2 p-4 text-center">
            <Copy className="w-8 h-8 text-muted-soft" />
            <p className="text-xs font-medium text-mist">Scenario simulation</p>
            <p className="text-[10px] text-muted-soft">Planned — interventions and mitigation</p>
          </div>
          <div className="flex flex-col items-center gap-3 rounded-xl border border-border-soft bg-surface-2 p-4 text-center">
            <Network className="w-8 h-8 text-muted-soft" />
            <p className="text-xs font-medium text-mist">Sensor network sync</p>
            <p className="text-[10px] text-muted-soft">Planned — live data integration</p>
          </div>
        </CardContent>
      </Card>

      <div className="flex items-center gap-2 text-[10px] text-muted-soft italic">
        This page is a meaningful placeholder. No digital twin functionality is implemented in
        Phase 1.
      </div>
    </div>
  )
}

export default DigitalTwinPage
