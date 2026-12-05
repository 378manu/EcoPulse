import { MapPin, Navigation } from 'lucide-react'
import { cn } from '@/utils/cn'
import { Dropdown, DropdownItem, DropdownSeparator } from '@/components/common/Dropdown'
import { useLocationContext } from '@/hooks/locationContext'

function LocationSelector({ location, locations, selectLocation }) {
  return (
    <Dropdown
      trigger={
        <div className="flex items-center gap-2 rounded-lg border border-border-soft bg-surface-3 px-2.5 py-1.5 text-xs">
          <MapPin className="w-3 h-3 text-muted shrink-0" />
          <span className="text-mist font-medium truncate max-w-[110px] sm:max-w-[160px]">
            {location.name}
          </span>
          <span className="hidden text-[10px] text-muted-soft sm:inline">{location.district}</span>
        </div>
      }
      triggerLabel={`Select location, current location: ${location.name}`}
      triggerClassName="min-w-0 sm:min-w-[150px]"
      contentClassName="w-64"
    >
      <div className="px-2 py-2">
        <p className="px-3 py-1 text-[10px] font-semibold text-muted uppercase tracking-wider">
          Preset Locations
        </p>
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

export function Topbar({ title, subtitle }) {
  const { location, locations, selectLocation, requestGeolocation, geoStatus } = useLocationContext()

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

        <div className="flex shrink-0 items-center gap-2">
          <button
            type="button"
            onClick={requestGeolocation}
            disabled={geoStatus === 'requesting'}
            className="inline-flex items-center gap-1.5 rounded-lg border border-border-soft bg-surface-3 px-2.5 py-1.5 text-xs text-mist hover:bg-surface-2 transition-colors disabled:opacity-60"
          >
            <Navigation className="w-3.5 h-3.5 text-emerald-soft" />
            <span className="hidden sm:inline">
              {geoStatus === 'requesting' ? 'Locating…' : 'Detect Location'}
            </span>
          </button>
          <span className="hidden md:inline-block rounded-full border border-amber-soft bg-amber-soft px-2.5 py-0.5 text-[10px] font-medium text-amber">
            Informational Only · Not Medical Advice
          </span>
        </div>
      </div>
    </header>
  )
}

export default Topbar
