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
    <div className="min-h-screen bg-background text-text-primary selection:bg-accent-light overflow-x-hidden">
      <LocationProvider>
        <MonitoringProvider>
          <ProfileProvider>
            <Sidebar />
            <div className="lg:pl-72 relative min-h-screen flex flex-col pb-16 lg:pb-0 bg-background text-text-primary">
              <Topbar title={meta.title} subtitle={meta.subtitle} />
              <main className="flex-1 mx-auto w-full max-w-7xl px-4 py-6 lg:px-6 lg:py-8">
                <Outlet />
              </main>
              <footer className="border-t border-border-subtle bg-surface px-4 py-4 lg:px-6">
                <div className="mx-auto max-w-7xl flex items-center gap-2 text-xs text-text-secondary">
                  <ShieldAlert className="w-4 h-4 shrink-0 text-text-primary" />
                  <span>EcoPulse 2.0 is not a medical tool. General environmental guidance only.</span>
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
