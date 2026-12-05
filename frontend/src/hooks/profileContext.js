import { createContext, useContext } from 'react'

export const ProfileContext = createContext(null)

export function useProfileContext() {
  const ctx = useContext(ProfileContext)
  if (!ctx) {
    throw new Error('useProfileContext must be used inside a ProfileProvider')
  }
  return ctx
}
