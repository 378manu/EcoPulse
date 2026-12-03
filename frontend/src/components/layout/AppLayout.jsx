import { Outlet } from 'react-router-dom'
import { Sidebar } from '@/components/layout/Sidebar'
import { Topbar } from '@/components/layout/Topbar'
import { LocationProvider } from '@/hooks/useLocation'

export function AppLayout() {
  return (
    <div className="min-h-screen bg-canvas text-mist selection:bg-emerald/30 overflow-x-hidden">
      <LocationProvider>
        <Sidebar />
        <div className="lg:pl-72 relative min-h-screen">
          <Topbar title="Overview" subtitle="Environmental intelligence at neighbourhood level" />
          <main className="mx-auto max-w-7xl px-4 py-6 lg:px-6 lg:py-8">
            <Outlet />
          </main>
        </div>
      </LocationProvider>
    </div>
  )
}

export default AppLayout
