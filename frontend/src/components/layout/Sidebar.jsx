import { useState, useEffect } from 'react'
import { useLocation, NavLink } from 'react-router-dom'
import {
  Home,
  Activity,
  ShieldCheck,
  Map,
  Gauge,
  Sparkles,
  User,
  Menu,
  X,
  Leaf,
  MapPin,
} from 'lucide-react'
import { cn } from '@/utils/cn'

const NAV_ITEMS = [
  { to: '/', label: 'Home', shortLabel: 'Home', icon: Home },
  { to: '/check', label: 'Area Check', shortLabel: 'Check', icon: MapPin },
  { to: '/monitoring', label: 'Monitoring', shortLabel: 'Monitor', icon: Activity },
  { to: '/recommendations', label: 'Recommendations', shortLabel: 'Actions', icon: ShieldCheck },
  { to: '/risk-map', label: 'H3 Risk Map', shortLabel: 'Map', icon: Map },
  { to: '/csi', label: 'CSI Score', shortLabel: 'CSI', icon: Gauge },
  { to: '/explanation', label: 'Easy Understanding', shortLabel: 'Easy', icon: Sparkles },
  { to: '/profile', label: 'Profile', shortLabel: 'Profile', icon: User },
]

function navLinkClass({ isActive }) {
  return cn(
    'flex items-center gap-3 min-h-[44px] rounded-lg px-3 py-2.5 text-xs transition-colors',
    isActive
      ? 'bg-accent-light text-text-primary font-semibold border-r-2 border-accent-green'
      : 'font-medium text-text-secondary hover:bg-accent-light/50 hover:text-text-primary border-r-2 border-transparent'
  )
}

function isActiveClass(route, current) {
  return route === '/' ? current === route : current.startsWith(route)
}

export function Sidebar({ open = true, onClose }) {
  const location = useLocation()
  const [mobileOpen, setMobileOpen] = useState(false)
  const [isMobile, setIsMobile] = useState(
    () =>
      typeof window !== 'undefined' &&
      typeof window.matchMedia === 'function' &&
      window.matchMedia('(max-width: 1023px)').matches
  )

  useEffect(() => {
    if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return undefined
    const mediaQuery = window.matchMedia('(max-width: 1023px)')
    const updateIsMobile = (event) => setIsMobile(event.matches)
    mediaQuery.addEventListener('change', updateIsMobile)
    return () => mediaQuery.removeEventListener('change', updateIsMobile)
  }, [])

  const visible = isMobile ? mobileOpen : open

  const sidebarClass = cn(
    'fixed inset-y-0 left-0 z-50 w-72 flex flex-col border-r border-border-subtle bg-background transition-transform duration-300 ease-in-out lg:translate-x-0 lg:flex',
    visible ? 'translate-x-0' : '-translate-x-full'
  )

  return (
    <>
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
          <div className="flex items-center gap-2.5 px-5 py-5 border-b border-border-subtle">
            <div className="w-9 h-9 rounded-lg border border-accent-green bg-accent-green flex items-center justify-center text-on-accent">
              <Leaf className="w-5 h-5" aria-hidden="true" />
            </div>
            <div>
              <div className="text-sm font-bold text-text-primary tracking-tight leading-none">
                EcoPulse
              </div>
              <div className="text-[11px] text-text-secondary leading-none mt-1">
                Environmental Intelligence
              </div>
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
                  <Icon
                    className={cn(
                      'w-4 h-4 shrink-0',
                      isActiveClass(item.to, location.pathname)
                        ? 'text-text-primary'
                        : 'text-text-secondary'
                    )}
                  />
                  {item.label}
                </NavLink>
              )
            })}
          </nav>

          <div className="px-4 py-4 border-t border-border-subtle">
            <div className="flex items-center gap-3 text-xs">
              <div className="w-2 h-2 rounded-full bg-accent-green animate-pulse" />
              <span className="text-text-secondary">Neighbourhood monitoring</span>
            </div>
          </div>
        </aside>

        {isMobile && (
          <button
            type="button"
            onClick={() => setMobileOpen((p) => !p)}
            className={cn(
              'fixed z-50 left-3 top-2.5 min-w-[44px] min-h-[44px] flex items-center justify-center rounded-lg border border-border-subtle bg-surface px-2.5 py-2 text-xs text-text-primary shadow-card lg:hidden cursor-pointer',
              mobileOpen ? 'bg-accent-light border-accent-green' : ''
            )}
            aria-label={mobileOpen ? 'Close navigation' : 'Open navigation'}
            aria-expanded={mobileOpen}
            aria-controls="primary-navigation"
          >
            {mobileOpen ? <X className="w-4 h-4" /> : <Menu className="w-4 h-4" />}
          </button>
        )}
      </div>

      {/* Mobile bottom navigation bar */}
      <nav
        aria-label="Mobile navigation"
        className="fixed bottom-0 inset-x-0 z-40 border-t border-border-subtle bg-background/95 backdrop-blur-md lg:hidden"
      >
        <div className="grid grid-cols-4 sm:grid-cols-8 gap-0.5 px-1 py-1.5">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon
            const active = isActiveClass(item.to, location.pathname)
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                className={cn(
                  'flex flex-col items-center justify-center gap-0.5 min-h-[44px] rounded-md py-1 text-[10px] transition-colors',
                  active
                    ? 'bg-accent-light text-text-primary font-semibold border-b-2 border-accent-green'
                    : 'font-medium text-text-secondary hover:text-text-primary'
                )}
              >
                <Icon className="w-4 h-4" />
                <span className="truncate max-w-full px-0.5">{item.shortLabel}</span>
              </NavLink>
            )
          })}
        </div>
      </nav>
    </>
  )
}

export default Sidebar
