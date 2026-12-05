import { Loader2, RefreshCw } from 'lucide-react'
import { AreaLocationPicker } from '@/components/home/AreaLocationPicker'

export function CheckMyAreaPanel({
  phase,
  isLoading,
  showPicker,
  setShowPicker,
  deniedMessage,
  checkedLocation,
  currentLocation,
  results,
  onSelectLocation,
  onRetry,
}) {
  if (phase === 'idle' && !showPicker && !results) {
    return null
  }

  const activePlace = checkedLocation || currentLocation

  return (
    <section
      aria-live="polite"
      aria-label="Your area check results"
      className="space-y-4"
    >
      {showPicker && (
        <AreaLocationPicker
          deniedMessage={deniedMessage}
          currentLocation={currentLocation}
          onSelectLocation={onSelectLocation}
          onCancel={results ? () => setShowPicker(false) : null}
        />
      )}

      {isLoading && (
        <div
          role="status"
          className="flex items-center gap-3 rounded-xl border border-border-subtle bg-surface p-5 text-base font-medium text-text-primary shadow-card"
        >
          <Loader2 className="w-5 h-5 animate-spin text-text-primary shrink-0" />
          <span>Checking the air and weather around you...</span>
        </div>
      )}

      {phase === 'done' && results && (
        <div className="rounded-2xl border border-border-subtle bg-surface p-5 sm:p-6 shadow-card space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="text-base font-semibold text-text-primary">
              Results ready for{' '}
              {activePlace?.exactAddress || activePlace?.name || 'your area'}
            </p>
            <button
              type="button"
              onClick={onRetry}
              className="inline-flex items-center justify-center gap-2 min-h-[44px] rounded-lg border border-text-primary bg-transparent px-4 py-2 text-sm font-medium text-text-primary hover:bg-accent-light transition-colors cursor-pointer"
            >
              <RefreshCw className="w-4 h-4" />
              Try again
            </button>
          </div>
        </div>
      )}
    </section>
  )
}

export default CheckMyAreaPanel
