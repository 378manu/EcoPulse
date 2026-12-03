import { useState, useMemo } from 'react'
import { DEMO_LOCATIONS } from '@/lib/demoData'
import { LocationContext } from '@/hooks/locationContext'

export function LocationProvider({ children }) {
  const [selectedId, setSelectedId] = useState(DEMO_LOCATIONS[0].id)
  const location = useMemo(
    () => DEMO_LOCATIONS.find((l) => l.id === selectedId) || DEMO_LOCATIONS[0],
    [selectedId]
  )

  return (
    <LocationContext.Provider value={{ location, locations: DEMO_LOCATIONS, selectLocation: setSelectedId }}>
      {children}
    </LocationContext.Provider>
  )
}
