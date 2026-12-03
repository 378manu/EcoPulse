/**
 * Lightweight class name combiner. Joins conditionally supplied classes into a
 * single string without external dependencies.
 */
export function cn(...inputs) {
  const classes = []
  for (const input of inputs) {
    if (!input) continue
    if (typeof input === 'string' || typeof input === 'number') {
      classes.push(input)
    } else if (Array.isArray(input)) {
      classes.push(cn(...input))
    } else if (typeof input === 'object') {
      for (const [key, value] of Object.entries(input)) {
        if (value) classes.push(key)
      }
    }
  }
  return classes.filter(Boolean).join(' ')
}
