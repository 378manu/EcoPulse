import { useState, useEffect, useCallback } from 'react'

const STORAGE_KEY = 'ecopulse_theme'

function getInitialTheme() {
  if (typeof window === 'undefined') return 'light'
  try {
    const saved = window.localStorage?.getItem(STORAGE_KEY)
    if (saved === 'dark' || saved === 'light') return saved
  } catch {
    // Ignore storage access errors
  }
  return 'light'
}

export function useTheme() {
  const [theme, setThemeState] = useState(getInitialTheme)

  useEffect(() => {
    if (typeof document === 'undefined') return
    const root = document.documentElement
    root?.setAttribute?.('data-theme', theme)
    if (theme === 'dark') {
      root?.classList?.add?.('dark')
    } else {
      root?.classList?.remove?.('dark')
    }
  }, [theme])

  const setTheme = useCallback((next) => {
    const valid = next === 'dark' ? 'dark' : 'light'
    setThemeState(valid)
    if (typeof window !== 'undefined') {
      try {
        window.localStorage?.setItem(STORAGE_KEY, valid)
      } catch {
        // Ignore storage write errors
      }
    }
  }, [])

  const toggleTheme = useCallback(() => {
    setThemeState((prev) => {
      const next = prev === 'dark' ? 'light' : 'dark'
      if (typeof window !== 'undefined') {
        try {
          window.localStorage?.setItem(STORAGE_KEY, next)
        } catch {
          // Ignore storage write errors
        }
      }
      return next
    })
  }, [])

  return {
    theme,
    isDark: theme === 'dark',
    setTheme,
    toggleTheme,
  }
}

export default useTheme
