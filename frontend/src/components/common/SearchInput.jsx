import { useState, useCallback } from 'react'
import { Search, X } from 'lucide-react'
import { cn } from '@/utils/cn'

export function SearchInput({
  value,
  onChange,
  placeholder = 'Search locations, reports…',
  className,
  onClear,
}) {
  const [isEmpty, setIsEmpty] = useState(!value)

  const handleChange = useCallback(
    (e) => {
      setIsEmpty(!e.target.value)
      if (onChange) onChange(e)
    },
    [onChange]
  )

  const handleClear = useCallback(
    (e) => {
      e.stopPropagation()
      setIsEmpty(true)
      if (onClear) onClear()
    },
    [onClear]
  )

  return (
    <div className={cn('relative', className)}>
      <div className="absolute left-3 top-1/2 -translate-y-1/2 text-muted pointer-events-none">
        <Search className="w-4 h-4" />
      </div>
      <input
        type="search"
        value={value ?? ''}
        onChange={handleChange}
        placeholder={placeholder}
        aria-label="Search locations and reports"
        className={cn(
          'w-64 pl-9 pr-8 h-9 rounded-lg border border-border-soft bg-surface-3 px-3 text-xs text-mist placeholder:text-muted-soft focus:border-emerald focus:outline-none transition-colors',
          className
        )}
      />
      {!isEmpty && onClear && (
        <button
          type="button"
          onClick={handleClear}
          className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-soft hover:text-mist"
          aria-label="Clear search"
        >
          <X className="w-3 h-3" />
        </button>
      )}
    </div>
  )
}

export default SearchInput
