import { Outlet, useLocation } from 'react-router-dom'
import { ShieldAlert } from 'lucide-react'
import { Sidebar } from '@/components/layout/Sidebar'
import { Topbar } from '@/components/layout/Topbar'
import { LocationProvider } from '@/hooks/useLocation'
import { MonitoringProvider } from '@/hooks/useMonitoring'
import { ProfileProvider } from '@/hooks/useProfile'

const PAGE_TITLES = {
  '/': {
    title: 'Home',
    subtitle: 'Overview of EcoPulse 2.0 environmental intelligence features',
  },
  '/monitoring': {
    title: 'Location Monitoring',
    subtitle: 'Feature 1 · Live weather & model-based air quality with provenance',
  },
  '/recommendations': {
    title: 'Smart Recommendations',
    subtitle: 'Feature 7 · Coordinated rule-based environmental guidance',
  },
  '/risk-map': {
    title: 'Neighbourhood H3 Risk Map',
    subtitle: 'Feature 3 · Resolution 7 H3 hexagons with readiness & missing reasons',
  },
  '/csi': {
    title: 'Combined Stress Index (CSI)',
    subtitle: 'Feature 4 · Prototype backend index combining air & heat risk',
  },
  '/explanation': {
    title: 'AI Risk Explanation',
    subtitle: 'Feature 5 · Plain-language explanation validated against backend data',
  },
  '/profile': {
    title: 'Personal Environmental Profile',
    subtitle: 'Feature 2 · Optional preferences & consent-guarded personal settings',
  },
}

export function AppLayout() {
  const { pathname } = useLocation()
  const meta = PAGE_TITLES[pathname] || {
    title: 'EcoPulse 2.0',
    subtitle: 'Environmental intelligence at neighbourhood level',
  }

  return (
    <div className="min-h-screen bg-canvas text-mist selection:bg-emerald/30 overflow-x-hidden">
      <LocationProvider>
        <MonitoringProvider>
          <ProfileProvider>
            <Sidebar />
            <div className="lg:pl-72 relative min-h-screen flex flex-col pb-16 lg:pb-0">
              <Topbar title={meta.title} subtitle={meta.subtitle} />
              <main className="flex-1 mx-auto w-full max-w-7xl px-4 py-6 lg:px-6 lg:py-8">
                <Outlet />
              </main>
              <footer className="border-t border-border-soft bg-surface/60 px-4 py-4 lg:px-6">
                <div className="mx-auto max-w-7xl flex items-center gap-2 text-xs text-amber">
                  <ShieldAlert className="w-4 h-4 shrink-0" />
                  <span>
                    <strong className="font-semibold">Not a medical tool:</strong> EcoPulse 2.0 is
                    an informational environmental platform and prototype index. It does not provide
                    medical diagnoses or health advice.
                  </span>
                </div>
              </footer>
            </div>
          </ProfileProvider>
        </MonitoringProvider>
      </LocationProvider>
    </div>
  )
}

export default AppLayout
