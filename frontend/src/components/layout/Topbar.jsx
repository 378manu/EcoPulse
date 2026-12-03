import { useState } from 'react'
import { Bell, User, MapPin } from 'lucide-react'
import { cn } from '@/utils/cn'
import { Dropdown, DropdownItem, DropdownSeparator } from '@/components/common/Dropdown'
import { SearchInput } from '@/components/common/SearchInput'
import { useLocationContext } from '@/hooks/locationContext'
import { DEMO_ALERTS } from '@/lib/demoData'

function LocationSelector({ location, locations, selectLocation }) {
  return (
    <Dropdown
      trigger={
        <div className="flex items-center gap-2 rounded-lg border border-border-soft bg-surface-3 px-2.5 py-1.5 text-xs">
          <MapPin className="w-3 h-3 text-muted shrink-0" />
          <span className="text-mist font-medium truncate max-w-[90px] sm:max-w-[120px]">{location.name}</span>
          <span className="hidden text-[10px] text-muted-soft sm:inline">{location.district}</span>
        </div>
      }
      triggerLabel={`Select location, current location: ${location.name}`}
      triggerClassName="min-w-0 sm:min-w-[150px]"
      contentClassName="w-64"
    >
      <div className="px-2 py-2">
        <p className="px-3 py-1 text-[10px] font-semibold text-muted uppercase tracking-wider">Select location</p>
      </div>
      <DropdownSeparator />
      {locations.map((loc) => (
        <DropdownItem
          key={loc.id}
          onClick={() => selectLocation(loc.id)}
          className={cn(
            'justify-between text-sm',
            location.id === loc.id ? 'bg-emerald-subtle text-emerald-soft' : ''
          )}
        >
          <span className="flex items-center gap-2 truncate">
            <MapPin className="w-3 h-3 shrink-0 text-muted-soft" />
            {loc.name}
          </span>
          {location.id === loc.id && (
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-soft shrink-0" />
          )}
        </DropdownItem>
      ))}
    </Dropdown>
  )
}

function NotificationBell() {
  const [open, setOpen] = useState(false)

  return (
    <Dropdown
      trigger={
        <span className="relative p-2 text-muted hover:text-mist transition-colors">
          <Bell className="w-5 h-5" />
          <span className="absolute top-1 right-1 w-2 h-2 rounded-full bg-rose" />
        </span>
      }
      open={open}
      onOpenChange={setOpen}
      triggerLabel="Notifications"
      triggerClassName="shrink-0"
      contentClassName="w-72 p-1"
    >
      <div className="px-3 py-2 flex items-center justify-between border-b border-border-soft">
        <p className="text-[10px] font-semibold text-muted uppercase tracking-wider">Recent alerts</p>
        <button
          type="button"
          className="text-[10px] text-emerald-soft underline underline-offset-2 hover:text-emerald"
          onClick={(e) => { e.stopPropagation(); setOpen(false) }}
        >
          Dismiss all
        </button>
      </div>
      <div className="max-h-60 overflow-y-auto">
        {DEMO_ALERTS.map((alert) => (
          <div
            key={alert.id}
            className="flex flex-col gap-1 px-3 py-2.5 hover:bg-surface-3 cursor-pointer transition-colors"
          >
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs text-mist font-medium truncate">{alert.title}</span>
              <span className="text-[10px] text-muted-soft">{alert.time}</span>
            </div>
            <div className="flex items-center gap-1.5">
              <span className={cn(
                'inline-flex items-center rounded-full border px-1.5 py-0.5 text-[10px] font-medium',
                alert.severity === 'moderate'
                  ? 'border-amber-soft text-amber bg-amber-soft'
                  : 'border-emerald-subtle text-emerald-soft bg-emerald-subtle'
              )}>
                {alert.severity}
              </span>
              <span className="text-[10px] text-muted">{alert.location}</span>
              <BadgeDemo className="ml-auto" />
            </div>
          </div>
        ))}
        <div className="px-3 py-2 border-t border-border-soft">
          <p className="text-[10px] text-muted italic">{DEMO_ALERTS.length} sample alerts shown</p>
        </div>
      </div>
    </Dropdown>
  )
}

function BadgeDemo({ className }) {
  return (
    <span className={cn('inline-flex items-center rounded-full border px-1.5 py-0.5 text-[10px] font-medium border-emerald-subtle text-emerald-soft bg-emerald-subtle', className)}>
      Demo
    </span>
  )
}

function UserProfile() {
  return (
    <Dropdown
      trigger={
        <div className="flex items-center gap-2 shrink-0">
          <div className="hidden flex-col items-end sm:flex">
            <div className="text-xs text-mist font-medium">Demo user</div>
            <div className="text-[10px] text-muted-soft">ecopulse.demo@example.test</div>
          </div>
          <div className="w-8 h-8 rounded-full border border-border-soft bg-surface-3 flex items-center justify-center text-xs font-medium text-mist">
            EM
          </div>
        </div>
      }
      triggerLabel="Demo user profile"
      triggerClassName="shrink-0"
      contentClassName="w-56 p-1"
    >
      <DropdownItem href="/settings" className="text-sm">
        <User className="w-4 h-4 shrink-0 text-muted" />
        Settings
      </DropdownItem>
      <DropdownSeparator />
      <DropdownItem className="text-xs text-rose-soft text-sm">
        <span className="flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-surface-3 shrink-0" />
          Prototype mode — no backend account
        </span>
      </DropdownItem>
    </Dropdown>
  )
}

export function Topbar({ title, subtitle }) {
  const { location, locations, selectLocation } = useLocationContext()
  const [search, setSearch] = useState('')

  return (
    <header className="sticky top-0 z-40 border-b border-border-soft bg-surface/80 backdrop-blur-md supports-[backdrop-filter]:bg-surface/60">
      <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 pl-14 sm:px-4">
        <div className="flex min-w-0 flex-1 items-center gap-2 sm:gap-4">
          <div className="flex min-w-0 flex-col gap-0.5">
            <h1 className="text-sm font-semibold text-mist">{title}</h1>
            {subtitle && <p className="hidden text-xs text-muted sm:block">{subtitle}</p>}
          </div>
          <LocationSelector
            location={location}
            locations={locations}
            selectLocation={selectLocation}
          />
        </div>

        <div className="hidden sm:flex-1 sm:max-w-[420px]">
          <SearchInput value={search} onChange={(e) => setSearch(e.target.value)} />
        </div>

        <div className="flex shrink-0 items-center gap-2 sm:gap-3">
          <NotificationBell />
          <UserProfile />
        </div>
      </div>
    </header>
  )
}

export default Topbar
