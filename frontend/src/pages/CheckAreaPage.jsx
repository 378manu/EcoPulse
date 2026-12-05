import { useState, useEffect, useCallback, useMemo } from 'react'
import { Link, useLocation, useSearchParams } from 'react-router-dom'
import { ArrowLeft, Loader2, RefreshCw } from 'lucide-react'
import { AreaLocationPicker } from '@/components/home/AreaLocationPicker'
import { useLocationContext } from '@/hooks/locationContext'
import { executeAreaCheck } from '@/hooks/useCheckMyArea'

function parseCoord(raw, min, max) {
  if (raw == null || raw === '') return null
  const num = Number(raw)
  if (!Number.isFinite(num) || num < min || num > max) return null
  return num
}

export function CheckAreaPage({
  areaCheckServices,
  initialResults = null,
  initialDenied = false,
} = {}) {
  const [searchParams, setSearchParams] = useSearchParams()
  const routerLocation = useLocation()
  const { location: ctxLocation, selectLocation, setManualCoordinates } = useLocationContext()

  const deniedParam = searchParams.get('denied') === '1' || initialDenied
  const queryLat = parseCoord(searchParams.get('lat'), -90, 90)
  const queryLon = parseCoord(searchParams.get('lon') ?? searchParams.get('lng'), -180, 180)

  const [manualOverride, setManualOverride] = useState(null)
  const [pickerOpen, setPickerOpen] = useState(false)
  const [reloadTick, setReloadTick] = useState(0)

  const targetCoords = useMemo(() => {
    if (manualOverride) return manualOverride
    if (queryLat != null && queryLon != null) {
      return { lat: queryLat, lng: queryLon }
    }
    if (!deniedParam && ctxLocation?.lat != null && ctxLocation?.lng != null) {
      return { lat: ctxLocation.lat, lng: ctxLocation.lng }
    }
    return null
  }, [manualOverride, queryLat, queryLon, deniedParam, ctxLocation])

  const targetKey = targetCoords
    ? `${targetCoords.lat.toFixed(5)},${targetCoords.lng.toFixed(5)}#${reloadTick}`
    : null

  const [checkState, setCheckState] = useState(() =>
    initialResults
      ? { key: targetKey || 'initial', results: initialResults }
      : { key: null, results: null }
  )

  useEffect(() => {
    if (!targetCoords || !targetKey || initialResults) return undefined
    const controller = typeof AbortController !== 'undefined' ? new AbortController() : null
    let active = true

    executeAreaCheck({
      latitude: targetCoords.lat,
      longitude: targetCoords.lng,
      services: areaCheckServices,
      signal: controller?.signal,
    }).then((nextResults) => {
      if (!active || controller?.signal?.aborted) return
      setCheckState({ key: targetKey, results: nextResults })
    })

    return () => {
      active = false
      controller?.abort()
    }
  }, [targetKey, targetCoords, areaCheckServices, initialResults])

  const isLoading = Boolean(targetKey) && checkState.key !== targetKey
  const results = checkState.key === targetKey || initialResults ? checkState.results : null
  const showDeniedNotice = deniedParam && !manualOverride && queryLat == null
  const showPicker = pickerOpen || showDeniedNotice

  const deniedMessage = showDeniedNotice
    ? routerLocation.state?.deniedMessage ||
      'Location permission was refused. Type your city or pick a point on the map.'
    : null

  const activePlace = useMemo(() => {
    if (manualOverride?.meta) return manualOverride.meta
    if (
      routerLocation.state?.location &&
      targetCoords &&
      Math.abs(routerLocation.state.location.lat - targetCoords.lat) < 0.0005 &&
      Math.abs(routerLocation.state.location.lng - targetCoords.lng) < 0.0005
    ) {
      return routerLocation.state.location
    }
    if (
      ctxLocation &&
      targetCoords &&
      Math.abs(ctxLocation.lat - targetCoords.lat) < 0.0005 &&
      Math.abs(ctxLocation.lng - targetCoords.lng) < 0.0005
    ) {
      return ctxLocation
    }
    if (targetCoords) {
      return {
        lat: targetCoords.lat,
        lng: targetCoords.lng,
        name: `${targetCoords.lat.toFixed(2)}, ${targetCoords.lng.toFixed(2)}`,
      }
    }
    return ctxLocation
  }, [manualOverride, routerLocation.state, targetCoords, ctxLocation])

  const handleSelectManualArea = useCallback(
    (lat, lng, meta) => {
      if (meta?.id && meta.source === 'preset') {
        selectLocation(meta.id)
      } else if (setManualCoordinates) {
        setManualCoordinates(lat, lng, meta?.name || 'Selected area', {
          district: meta?.district,
          exactAddress: meta?.exactAddress,
          source: 'manual',
        })
      }
      setPickerOpen(false)
      setManualOverride({ lat, lng, meta })
      setSearchParams({ lat: String(lat), lon: String(lng) }, { replace: true })
    },
    [selectLocation, setManualCoordinates, setSearchParams]
  )

  const handleRetry = useCallback(() => {
    setReloadTick((t) => t + 1)
  }, [])

  return (
    <div className="space-y-6" aria-live="polite">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          to="/"
          className="inline-flex items-center gap-2 min-h-[44px] rounded-lg border border-text-primary bg-transparent px-4 py-2 text-base font-medium text-text-primary hover:bg-accent-light transition-colors"
        >
          <ArrowLeft className="w-4 h-4 shrink-0" />
          ← Back to home
        </Link>

        {results && (
          <button
            type="button"
            onClick={handleRetry}
            className="inline-flex items-center justify-center gap-2 min-h-[44px] w-full sm:w-auto rounded-lg border border-text-primary bg-transparent px-4 py-2 text-base font-medium text-text-primary hover:bg-accent-light transition-colors cursor-pointer"
          >
            <RefreshCw className="w-4 h-4" />
            Try again
          </button>
        )}
      </div>

      {showPicker && (
        <AreaLocationPicker
          deniedMessage={deniedMessage}
          currentLocation={activePlace}
          onSelectLocation={handleSelectManualArea}
          onCancel={results ? () => setPickerOpen(false) : null}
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

      {results && !isLoading && (
        <div className="rounded-2xl border border-border-subtle bg-surface p-5 sm:p-6 shadow-card space-y-4">
          <h1 className="text-2xl font-bold text-text-primary">Where you are</h1>
          <p className="text-base text-text-primary">
            {activePlace?.exactAddress ||
              [activePlace?.name, activePlace?.district].filter(Boolean).join(', ') ||
              'Not available'}
          </p>
        </div>
      )}
    </div>
  )
}

export default CheckAreaPage
