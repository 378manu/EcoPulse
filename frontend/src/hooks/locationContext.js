import { createContext, useContext } from 'react'

export const LocationContext = createContext(null)

export function useLocationContext() {
  const context = useContext(LocationContext)
  if (!context) throw new Error('useLocationContext must be used within a LocationProvider')
  return context
}
