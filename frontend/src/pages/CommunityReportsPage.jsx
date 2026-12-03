import { FileText, Flag, Clock } from 'lucide-react'
import { SectionTitle } from '@/components/common/SectionTitle'
import { DemoLabel } from '@/components/common/DemoLabel'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/common/Card'
import { Badge } from '@/components/common/Badge'
import { DEMO_REPORTS, DEMO_ANALYTICS } from '@/lib/demoData'

export function CommunityReportsPage() {
  return (
    <div className="space-y-6">
      <SectionTitle
        title="Community reports"
        subtitle="Environmental observations submitted by residents"
        action={<DemoLabel />}
      />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="p-4 rounded-xl border border-border-soft bg-surface-2">
          <p className="text-[10px] font-semibold text-muted uppercase tracking-wider">Total reports</p>
          <p className="text-2xl font-bold text-mist mt-1">{DEMO_ANALYTICS.totalMonitoringPoints + 1}</p>
          <p className="text-[10px] text-muted mt-1">Demonstration data</p>
        </div>
        <div className="p-4 rounded-xl border border-border-soft bg-surface-2">
          <p className="text-[10px] font-semibold text-muted uppercase tracking-wider">Open reports</p>
          <p className="text-2xl font-bold text-mist mt-1 text-amber">
            {DEMO_REPORTS.filter((r) => r.status === 'open').length}
          </p>
          <p className="text-[10px] text-muted mt-1">Demonstration data</p>
        </div>
        <div className="p-4 rounded-xl border border-border-soft bg-surface-2">
          <p className="text-[10px] font-semibold text-muted uppercase tracking-wider">Reviewed</p>
          <p className="text-2xl font-bold text-mist mt-1">
            {DEMO_REPORTS.filter((r) => r.status === 'reviewed').length}
          </p>
          <p className="text-[10px] text-muted mt-1">Demonstration data</p>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="lg:col-span-8 space-y-6">
          <div className="flex flex-col gap-3">
            <h3 className="text-sm font-semibold text-mist">Recent reports</h3>
            <span className="text-[10px] text-emerald-soft">Demo data</span>
          </div>
          <div className="space-y-3">
            {DEMO_REPORTS.map((report) => (
              <Card key={report.id} padded className="hover:bg-surface-3 transition-colors border-gradient">
                <div className="flex items-start justify-between gap-3 mb-2">
                  <div>
                    <p className="text-sm font-semibold text-mist">{report.title}</p>
                    <p className="text-xs text-muted">{report.location}</p>
                  </div>
                  <Badge variant={report.status} size="sm">
                    {report.status}
                  </Badge>
                </div>
                <div className="flex items-center gap-2 text-xs text-muted">
                  <FileText className="w-3 h-3 shrink-0" />
                  <span>{report.category}</span>
                  <span className="w-px h-3 bg-border-soft" />
                  <Clock className="w-3 h-3 shrink-0" />
                  <span>{report.reportedAt}</span>
                </div>
              </Card>
            ))}
          </div>
        </div>

        <div className="lg:col-span-4 space-y-6">
          <Card padded borderGradient>
            <CardHeader>
              <CardTitle>Submit a report</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-muted mb-3">
                Community reporting and submission will be available in a later phase. The list
                above shows demonstration reports only.
              </p>
              <div className="rounded-lg border border-border-soft bg-surface-2 p-3 text-center">
                <Flag className="w-6 h-6 text-muted-soft mx-auto mb-2" />
                <p className="text-xs text-muted">Report submission — coming soon</p>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>

      <div className="mt-4 flex items-center gap-1.5 text-[10px] text-muted-soft italic">
        Demonstration data — not live measurements
      </div>
    </div>
  )
}

export default CommunityReportsPage
