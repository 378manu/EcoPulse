import { useState, useEffect } from 'react'
import { useLocation, NavLink } from 'react-router-dom'
import {
  LayoutDashboard,
  Map,
  Wind,
  ThermometerSun,
  LineChart,
  Box,
  FileText,
  Settings,
  Menu,
  X,
} from 'lucide-react'
import { cn } from '@/utils/cn'

const NAV_ITEMS = [
  { to: '/', label: 'Overview', icon: LayoutDashboard },
  { to: '/map', label: 'Environmental Map', icon: Map },
  { to: '/air-quality', label: 'Air Quality', icon: Wind },
  { to: '/heat-climate', label: 'Heat & Climate', icon: ThermometerSun },
  { to: '/analytics', label: 'Environmental Analytics', icon: LineChart },
  { to: '/digital-twin', label: 'Digital Twin', icon: Box },
  { to: '/community', label: 'Community Reports', icon: FileText },
  { to: '/settings', label: 'Settings', icon: Settings },
]

function navLinkClass({ isActive }) {
  return cn(
    'flex items-center gap-3 rounded-lg px-3 py-2.5 text-xs font-medium transition-colors',
    isActive
      ? 'bg-emerald-subtle text-emerald-soft border-r-2 border-emerald shadow-[0_0_0_1px_rgba(16,185,129,0.25)]'
      : 'text-muted-soft hover:bg-surface-3 hover:text-mist border-r-2 border-transparent'
  )
}

export function Sidebar({ open = true, onClose }) {
  const location = useLocation()
  const [mobileOpen, setMobileOpen] = useState(false)
  const [isMobile, setIsMobile] = useState(
    () => typeof window !== 'undefined' && window.matchMedia('(max-width: 1023px)').matches
  )

  useEffect(() => {
    const mediaQuery = window.matchMedia('(max-width: 1023px)')
    const updateIsMobile = (event) => setIsMobile(event.matches)
    mediaQuery.addEventListener('change', updateIsMobile)
    return () => mediaQuery.removeEventListener('change', updateIsMobile)
  }, [])

  const visible = isMobile ? mobileOpen : open

  const sidebarClass = cn(
    'fixed inset-y-0 left-0 z-50 w-72 flex flex-col border-r border-border bg-surface transition-transform duration-300 ease-in-out lg:translate-x-0 lg:flex',
    visible ? 'translate-x-0' : '-translate-x-full'
  )

  return (
    <div className="relative z-50">
      {isMobile && visible && (
        <div
          className="fixed inset-0 z-40 bg-black/40 backdrop-blur-sm"
          onClick={() => {
            setMobileOpen(false)
            onClose?.()
          }}
          aria-hidden="true"
        />
      )}
      <aside
        id="primary-navigation"
        className={sidebarClass}
        aria-label="Main navigation"
        aria-hidden={isMobile && !mobileOpen}
        inert={isMobile && !mobileOpen}
      >
        <div className="flex items-center gap-2.5 px-5 py-5 border-b border-border">
          <div className="w-8 h-8 rounded-lg border border-emerald-subtle bg-emerald-subtle flex items-center justify-center text-emerald-deep font-bold text-xs tracking-tighter uppercase">
            EP
          </div>
          <div>
            <div className="text-xs font-bold text-mist tracking-tighter uppercase leading-none">EcoPulse</div>
            <div className="text-[10px] text-muted leading-none">Environmental Intelligence</div>
          </div>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-0.5" aria-label="Primary navigation">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                className={navLinkClass}
                onClick={() => {
                  setMobileOpen(false)
                  onClose?.()
                }}
              >
                <Icon className={cn('w-4 h-4 shrink-0', isActiveClass(item.to, location.pathname) ? 'text-emerald-soft' : 'text-muted-soft')} />
                {item.label}
              </NavLink>
            )
          })}
        </nav>

        <div className="px-4 py-4 border-t border-border">
          <div className="flex items-center gap-3 text-xs">
            <div className="w-2 h-2 rounded-full bg-emerald-soft animate-pulse" />
            <span className="text-muted">System nominal</span>
          </div>
        </div>
      </aside>

      {isMobile && (
        <button
          type="button"
          onClick={() => setMobileOpen((p) => !p)}
          className={cn(
            'fixed z-50 left-4 top-4 rounded-lg border border-border-soft bg-surface px-3 py-2 text-xs text-mist shadow-elevated lg:hidden',
            mobileOpen ? 'text-emerald-soft border-emerald-subtle' : ''
          )}
          aria-label={mobileOpen ? 'Close navigation' : 'Open navigation'}
          aria-expanded={mobileOpen}
          aria-controls="primary-navigation"
        >
          {mobileOpen ? <X className="w-4 h-4" /> : <Menu className="w-4 h-4" />}
        </button>
      )}
    </div>
  )
}

function isActiveClass(route, current) {
  return route === '/' ? current === route : current.startsWith(route)
}

export default Sidebar
