import { createContext, useContext } from 'react'

export const MonitoringContext = createContext(null)

export function useMonitoringContext() {
  const ctx = useContext(MonitoringContext)
  if (!ctx) {
    throw new Error('useMonitoringContext must be used within a MonitoringProvider')
  }
  return ctx
}
