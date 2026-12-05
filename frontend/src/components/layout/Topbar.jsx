import { MapPin, Navigation, Sun, Moon, Database } from 'lucide-react'
import { cn } from '@/utils/cn'
import { Dropdown, DropdownItem, DropdownSeparator } from '@/components/common/Dropdown'
import { useLocationContext } from '@/hooks/locationContext'
import { useTheme } from '@/hooks/useTheme'

function LocationSelector({
  location,
  locations,
  snapshotLocations,
  dataSourceMode,
  setDataSourceMode,
  selectLocation,
  selectSnapshotLocation,
}) {
  return (
    <Dropdown
      trigger={
        <div className="flex items-center gap-2 min-h-[44px] sm:min-h-[38px] rounded-lg border border-border-subtle bg-surface px-3 py-1.5 text-xs">
          {dataSourceMode === 'snapshot' ? (
            <Database className="w-3.5 h-3.5 text-accent-green shrink-0" />
          ) : (
            <MapPin className="w-3.5 h-3.5 text-text-secondary shrink-0" />
          )}
          <span className="text-text-primary font-medium truncate max-w-[110px] sm:max-w-[160px]">
            {location.name}
          </span>
          <span className="hidden text-[11px] text-text-secondary sm:inline">
            {dataSourceMode === 'snapshot' ? 'Delhi snapshot' : location.district}
          </span>
        </div>
      }
      triggerLabel={`Select location or data mode, current: ${location.name}`}
      triggerClassName="min-w-0 sm:min-w-[150px]"
      contentClassName="w-72 max-h-[75vh] overflow-y-auto"
    >
      <div className="px-2 py-2 space-y-1">
        <p className="px-3 py-1 text-[10px] font-semibold text-text-secondary uppercase tracking-wider">
          Data Source
        </p>
        <DropdownItem
          onClick={() => setDataSourceMode('live')}
          className={cn(
            'justify-between text-sm',
            dataSourceMode === 'live' ? 'bg-accent-light text-text-primary font-semibold' : ''
          )}
        >
          <span className="flex items-center gap-2 truncate">
            <MapPin className="w-3.5 h-3.5 shrink-0 text-text-secondary" />
            Use live data
          </span>
          {dataSourceMode === 'live' && <span className="w-2 h-2 rounded-full bg-accent-green shrink-0" />}
        </DropdownItem>
        <DropdownItem
          onClick={() => setDataSourceMode('snapshot')}
          className={cn(
            'justify-between text-sm',
            dataSourceMode === 'snapshot' ? 'bg-accent-light text-text-primary font-semibold' : ''
          )}
        >
          <span className="flex items-center gap-2 truncate">
            <Database className="w-3.5 h-3.5 shrink-0 text-text-secondary" />
            Use Delhi snapshot
          </span>
          {dataSourceMode === 'snapshot' && <span className="w-2 h-2 rounded-full bg-accent-green shrink-0" />}
        </DropdownItem>
      </div>
      <DropdownSeparator />
      <div className="px-2 py-1.5">
        <p className="px-3 py-1 text-[10px] font-semibold text-text-secondary uppercase tracking-wider">
          Delhi Snapshot (8 Points)
        </p>
      </div>
      {snapshotLocations.map((loc) => (
        <DropdownItem
          key={loc.id}
          onClick={() => selectSnapshotLocation(loc.id)}
          className={cn(
            'justify-between text-sm',
            dataSourceMode === 'snapshot' && location.id === loc.id
              ? 'bg-accent-light text-text-primary font-semibold'
              : ''
          )}
        >
          <span className="flex items-center gap-2 truncate">
            <Database className="w-3.5 h-3.5 shrink-0 text-text-secondary" />
            {loc.name}
          </span>
          {dataSourceMode === 'snapshot' && location.id === loc.id && (
            <span className="w-2 h-2 rounded-full bg-accent-green shrink-0" />
          )}
        </DropdownItem>
      ))}
      <DropdownSeparator />
      <div className="px-2 py-1.5">
        <p className="px-3 py-1 text-[10px] font-semibold text-text-secondary uppercase tracking-wider">
          Preset Locations (Live)
        </p>
      </div>
      {locations.map((loc) => (
        <DropdownItem
          key={loc.id}
          onClick={() => selectLocation(loc.id)}
          className={cn(
            'justify-between text-sm',
            dataSourceMode === 'live' && location.id === loc.id
              ? 'bg-accent-light text-text-primary font-semibold'
              : ''
          )}
        >
          <span className="flex items-center gap-2 truncate">
            <MapPin className="w-3.5 h-3.5 shrink-0 text-text-secondary" />
            {loc.name}
          </span>
          {dataSourceMode === 'live' && location.id === loc.id && (
            <span className="w-2 h-2 rounded-full bg-accent-green shrink-0" />
          )}
        </DropdownItem>
      ))}
    </Dropdown>
  )
}

export function Topbar({ title, subtitle }) {
  const {
    location,
    locations,
    snapshotLocations = [],
    dataSourceMode = 'live',
    setDataSourceMode = () => {},
    selectLocation,
    selectSnapshotLocation = selectLocation,
    requestGeolocation,
    geoStatus,
  } = useLocationContext()
  const { isDark, toggleTheme } = useTheme()

  return (
    <header className="sticky top-0 z-40 border-b border-border-subtle bg-background/95 backdrop-blur-md supports-[backdrop-filter]:bg-background/85">
      <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-2.5 pl-16 lg:px-6 lg:py-3">
        <div className="flex min-w-0 flex-1 items-center gap-2 sm:gap-4">
          <div className="flex min-w-0 flex-col gap-0.5">
            <h1 className="text-base sm:text-lg font-semibold text-text-primary">{title}</h1>
            {subtitle && <p className="hidden text-xs text-text-secondary sm:block">{subtitle}</p>}
          </div>
          <LocationSelector
            location={location}
            locations={locations}
            snapshotLocations={snapshotLocations}
            dataSourceMode={dataSourceMode}
            setDataSourceMode={setDataSourceMode}
            selectLocation={selectLocation}
            selectSnapshotLocation={selectSnapshotLocation}
          />
        </div>

        <div className="flex shrink-0 items-center gap-2">
          <button
            type="button"
            onClick={toggleTheme}
            aria-label={isDark ? 'Switch to light theme' : 'Switch to dark theme'}
            aria-pressed={isDark}
            className="inline-flex items-center justify-center gap-1.5 min-h-[44px] sm:min-h-[38px] rounded-lg border border-text-primary bg-transparent px-3 py-1.5 text-xs font-medium text-text-primary hover:bg-accent-light transition-colors cursor-pointer"
          >
            {isDark ? (
              <>
                <Sun className="w-3.5 h-3.5 text-text-primary" />
                <span className="hidden sm:inline">Light</span>
              </>
            ) : (
              <>
                <Moon className="w-3.5 h-3.5 text-text-primary" />
                <span className="hidden sm:inline">Dark</span>
              </>
            )}
          </button>
          <button
            type="button"
            onClick={requestGeolocation}
            disabled={geoStatus === 'requesting'}
            className="inline-flex items-center justify-center gap-1.5 min-h-[44px] sm:min-h-[38px] rounded-lg border border-text-primary bg-transparent px-3 py-1.5 text-xs font-medium text-text-primary hover:bg-accent-light transition-colors disabled:opacity-60 cursor-pointer"
          >
            <Navigation className="w-3.5 h-3.5 text-text-primary" />
            <span className="hidden sm:inline">
              {geoStatus === 'requesting' ? 'Locating…' : 'Detect Location'}
            </span>
          </button>
          <span className="hidden md:inline-block rounded-full border border-border-subtle bg-accent-light px-2.5 py-0.5 text-[11px] font-medium text-text-primary">
            Informational Only · Not Medical Advice
          </span>
        </div>
      </div>
    </header>
  )
}

export default Topbar
