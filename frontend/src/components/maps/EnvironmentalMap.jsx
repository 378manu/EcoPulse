import { useState, useEffect, useMemo, useCallback } from 'react'
import { MapContainer, TileLayer, GeoJSON, useMap } from 'react-leaflet'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { cn } from '@/utils/cn'
import { X, Hexagon, Info, AlertCircle, RefreshCw, Database, Clock } from 'lucide-react'
import {
  RISK_METRICS,
  fetchGeoJsonCells,
  fetchHotspots,
  getPaletteTokens,
  riskBadgeClasses,
  scoreColor,
  scoreLabel,
} from '@/lib/riskService'
import { SkeletonLoader } from '@/components/common/SkeletonLoader'
import { SnapshotBadge } from '@/components/common/SnapshotNotice'

const HATCH_PATTERN_ID = 'ecopulse-insufficient-hatch'

function getScore(props, metric) {
  if (!props || metric === 'none') return null
  if (metric === 'air_pollution') return props.air_pollution_risk?.overall_score ?? null
  if (metric === 'heat_stress') return props.heat_stress_risk?.overall_score ?? null
  if (metric === 'compound_stress') return props.compound_stress?.csi ?? null
  return null
}

function readinessBadge(status) {
  switch (status) {
    case 'sufficient':
      return {
        label: 'Sufficient data',
        cls: 'border-border-subtle bg-risk-low text-risk-low-text',
      }
    case 'partial':
      return {
        label: 'Partial data',
        cls: 'border-border-muted bg-risk-moderate text-risk-moderate-text',
      }
    default:
      return {
        label: 'Insufficient data',
        cls: 'risk-hatched border-risk-insufficient-stroke text-risk-insufficient-text',
      }
  }
}

function CellDetailPanel({ cell, onClose, snapshotMode = false, snapshotCollectedAt = null }) {
  if (!cell) return null

  const air = cell.air_pollution_risk
  const heat = cell.heat_stress_risk
  const csi = cell.compound_stress
  const quality = cell.data_quality || {}
  const sources = Array.isArray(cell.sources) ? cell.sources : []
  const missingReasons = Array.isArray(cell.missing_reasons) ? cell.missing_reasons : []
  const parameters = cell.parameters || {}

  const airScore = air?.overall_score
  const heatScore = heat?.overall_score
  const csiScore = csi?.csi
  const readiness = readinessBadge(cell.readiness_status)
  const hasCellSnapshot = Boolean(quality?.has_data)
  const effectiveCollectedAt = snapshotCollectedAt || cell.newest_ts

  return (
    <div className="fixed right-0 top-0 bottom-0 z-50 w-full md:w-96 lg:w-[420px] flex flex-col bg-surface border-l border-border-subtle shadow-elevated">
      <div className="flex items-center justify-between p-4 border-b border-border-subtle bg-background">
        <div className="flex items-center gap-2 min-w-0">
          <Hexagon className="w-5 h-5 text-text-primary shrink-0" />
          <div className="min-w-0">
            <h3 className="font-semibold text-sm text-text-primary truncate">
              Cell {cell.h3_index?.slice(0, 12)}…
            </h3>
            <span
              className={cn(
                'inline-block mt-0.5 rounded-full border px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider',
                readiness.cls
              )}
            >
              {readiness.label}
            </span>
          </div>
        </div>
        <button
          type="button"
          onClick={onClose}
          className="min-w-[44px] min-h-[44px] inline-flex items-center justify-center rounded-lg border border-border-muted hover:bg-accent-light transition-colors text-text-primary"
          aria-label="Close cell details"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {snapshotMode && (
          <SnapshotBadge
            collectedAt={effectiveCollectedAt}
            hasSnapshot={hasCellSnapshot}
            isSnapshotMode={true}
            className="w-full justify-start"
          />
        )}
        <div className="grid grid-cols-3 gap-2 text-center">
          <div className="rounded-lg border border-border-subtle bg-background p-3">
            <p className="text-[10px] text-text-secondary uppercase tracking-wide">Air Risk</p>
            <p className="text-xl font-bold text-text-primary">
              {airScore != null ? Number(airScore).toFixed(1) : 'N/A'}
            </p>
            <span
              className={cn(
                'inline-block mt-1 rounded-full border px-1.5 py-0.5 text-[9px] font-semibold uppercase',
                riskBadgeClasses(airScore)
              )}
            >
              {airScore != null ? scoreLabel(airScore) : 'Unavailable'}
            </span>
          </div>
          <div className="rounded-lg border border-border-subtle bg-background p-3">
            <p className="text-[10px] text-text-secondary uppercase tracking-wide">Heat Risk</p>
            <p className="text-xl font-bold text-text-primary">
              {heatScore != null ? Number(heatScore).toFixed(1) : 'N/A'}
            </p>
            <span
              className={cn(
                'inline-block mt-1 rounded-full border px-1.5 py-0.5 text-[9px] font-semibold uppercase',
                riskBadgeClasses(heatScore)
              )}
            >
              {heatScore != null ? scoreLabel(heatScore) : 'Unavailable'}
            </span>
          </div>
          <div className="rounded-lg border border-border-subtle bg-background p-3">
            <p className="text-[10px] text-text-secondary uppercase tracking-wide">CSI</p>
            <p className="text-xl font-bold text-text-primary">
              {csiScore != null ? Number(csiScore).toFixed(1) : 'N/A'}
            </p>
            <span
              className={cn(
                'inline-block mt-1 rounded-full border px-1.5 py-0.5 text-[9px] font-semibold uppercase',
                riskBadgeClasses(csi?.category || csiScore)
              )}
            >
              {csiScore != null ? csi?.category || scoreLabel(csiScore) : 'Unavailable'}
            </span>
          </div>
        </div>

        <div className="rounded-lg border border-border-subtle bg-background p-3 space-y-2">
          <p className="text-xs font-semibold text-text-primary">Cell Metadata</p>
          <div className="grid grid-cols-2 gap-1 text-xs text-text-secondary">
            <span>H3 Index</span>
            <span className="font-mono text-text-primary break-all">{cell.h3_index}</span>
            <span>Resolution</span>
            <span className="text-text-primary">{cell.resolution}</span>
            <span>Approx. area</span>
            <span className="text-text-primary">Neighbourhood zone (~5 km²)</span>
            <span>Observations</span>
            <span className="text-text-primary">{quality.total_observations ?? 0}</span>
            <span>Parameters</span>
            <span className="text-text-primary">{(quality.parameters || []).length}</span>
          </div>
          {cell.newest_ts && (
            <p className="text-[11px] text-text-secondary flex items-center gap-1 pt-1 border-t border-border-muted">
              <Clock className="w-3 h-3 shrink-0" />
              <span>Latest observation: {new Date(cell.newest_ts).toLocaleString()}</span>
            </p>
          )}
        </div>

        <div className="rounded-lg border border-border-subtle bg-background p-3 space-y-2">
          <p className="text-xs font-semibold text-text-primary flex items-center gap-1.5">
            <Database className="w-3.5 h-3.5 text-text-primary" />
            Data Sources &amp; Measurement Type
          </p>
          {sources.length === 0 ? (
            <p className="text-xs text-text-secondary">Not available — no recorded sources in cell.</p>
          ) : (
            <div className="flex flex-wrap gap-1.5">
              {sources.map((src, idx) => (
                <span
                  key={`${src.source_id}-${src.measurement_type}-${idx}`}
                  className="inline-flex items-center gap-1 rounded border border-border-subtle bg-accent-light px-2 py-1 text-[11px] text-text-primary"
                >
                  <span className="font-medium">{src.provider}</span>
                  <span className="text-[10px] font-mono font-semibold">[{src.measurement_type}]</span>
                </span>
              ))}
            </div>
          )}
        </div>

        {Object.keys(parameters).length > 0 && (
          <div className="rounded-lg border border-border-subtle bg-background p-3 space-y-2">
            <p className="text-xs font-semibold text-text-primary">Aggregated Parameter Means</p>
            <div className="grid grid-cols-2 gap-2">
              {Object.entries(parameters).map(([pName, pVal]) => (
                <div
                  key={pName}
                  className="rounded border border-border-muted bg-surface px-2.5 py-1.5 text-xs"
                >
                  <span className="text-text-secondary block text-[10px]">{pName}</span>
                  <span className="font-semibold text-text-primary">
                    {pVal.mean != null ? Number(pVal.mean).toFixed(2) : 'N/A'}{' '}
                    {pVal.units?.[0] && pVal.units[0] !== 'dimensionless' ? pVal.units[0] : ''}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {air && air.overall_score != null && (
          <div className="rounded-lg border border-border-subtle bg-background p-3 space-y-2">
            <p className="text-xs font-semibold text-text-primary">Air Pollution Risk Details</p>
            <p className="text-xs text-text-secondary">
              Overall:{' '}
              <span className="text-text-primary font-semibold">
                {Number(air.overall_score).toFixed(1)} ({scoreLabel(air.overall_score)})
              </span>{' '}
              (Highest: {air.highest_contributor ?? '—'})
            </p>
            <p className="text-xs text-text-secondary">Missing pollutants: {air.missing_count ?? 0}</p>
            <div className="flex flex-wrap gap-1">
              {Object.entries(air.per_parameter || {}).map(([k, v]) => (
                <span
                  key={k}
                  className="px-2 py-0.5 rounded text-[10px] bg-surface text-text-primary border border-border-muted"
                >
                  {k}: {v.score_0_100?.toFixed(1)}
                </span>
              ))}
            </div>
          </div>
        )}

        {heat && heat.overall_score != null && (
          <div className="rounded-lg border border-border-subtle bg-background p-3 space-y-2">
            <p className="text-xs font-semibold text-text-primary">Heat Stress Risk Details</p>
            <p className="text-xs text-text-secondary">
              Overall:{' '}
              <span className="text-text-primary font-semibold">
                {Number(heat.overall_score).toFixed(1)} ({scoreLabel(heat.overall_score)})
              </span>
            </p>
            <p className="text-xs text-text-secondary">
              Valid params: {heat.valid_param_count ?? 0}/4, Missing:{' '}
              {heat.missing_params?.join(', ') || 'none'}
            </p>
            <div className="flex flex-wrap gap-1">
              {Object.entries(heat.per_parameter || {}).map(([k, v]) => (
                <span
                  key={k}
                  className="px-2 py-0.5 rounded text-[10px] bg-surface text-text-primary border border-border-muted"
                >
                  {k}: {v.value} {v.unit} {v.stress_flag ? '(Elevated)' : ''}
                </span>
              ))}
            </div>
          </div>
        )}

        {csi && csi.csi != null && (
          <div className="rounded-lg border border-border-subtle bg-background p-3 space-y-1.5">
            <p className="text-xs font-semibold text-text-primary">Combined Stress Index (CSI)</p>
            <p className="text-xs text-text-secondary">
              CSI: <span className="text-text-primary font-semibold">{Number(csi.csi).toFixed(1)}</span> —{' '}
              <span className="font-medium capitalize text-text-primary">
                {csi.category?.toLowerCase() || '—'}
              </span>
            </p>
            <p className="text-[11px] text-text-secondary">
              Formula: {csi.formula || '0.5 × Air + 0.5 × Heat'} ({csi.methodology_version || 'csi-prototype-v1'})
            </p>
            <p className="text-[11px] text-text-primary bg-risk-moderate border border-border-muted rounded px-2 py-1">
              {csi.label || 'Prototype index. Not a validated or medical score.'}
            </p>
          </div>
        )}

        {missingReasons.length > 0 && (
          <div className="rounded-lg border border-border-muted bg-risk-moderate p-3 space-y-1.5 text-xs text-risk-moderate-text">
            <p className="font-semibold flex items-center gap-1.5">
              <Info className="w-4 h-4 shrink-0" />
              Missing / Insufficient Data Reasons
            </p>
            <ul className="list-disc pl-4 space-y-1 text-[11px]">
              {missingReasons.map((reason, idx) => (
                <li key={idx}>{reason}</li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  )
}

function Legend({ riskMetric }) {
  const metric = RISK_METRICS[riskMetric] || RISK_METRICS.none
  if (!metric.colorField) return null

  return (
    <div className="absolute bottom-3 left-3 z-[400] bg-surface/95 backdrop-blur-sm px-3 py-2.5 rounded-xl border border-border-subtle shadow-panel min-w-[175px]">
      <p className="font-semibold text-xs text-text-primary mb-2 flex items-center gap-1.5">
        <Hexagon className="w-3.5 h-3.5 text-text-primary" />
        {metric.label}
      </p>
      <div className="space-y-1.5">
        {metric.legend.map((l, i) => (
          <div key={i} className="flex items-center gap-2 text-[11px] text-text-primary">
            <div
              className={cn(
                'w-4 h-4 rounded border border-border-muted shrink-0',
                l.hatched && 'risk-hatched'
              )}
              style={l.hatched ? undefined : { backgroundColor: l.color }}
            />
            <span>{l.label}</span>
          </div>
        ))}
      </div>
    </div>
  )
}

function HatchPatternInjector({ featuresKey }) {
  const map = useMap()

  useEffect(() => {
    const svg = map.getPanes()?.overlayPane?.querySelector('svg')
    if (!svg || typeof document === 'undefined') return
    const t = getPaletteTokens()
    let defs = svg.querySelector('defs')
    if (!defs) {
      defs = document.createElementNS('http://www.w3.org/2000/svg', 'defs')
      svg.insertBefore(defs, svg.firstChild)
    }
    let pattern = svg.querySelector(`#${HATCH_PATTERN_ID}`)
    if (!pattern) {
      pattern = document.createElementNS('http://www.w3.org/2000/svg', 'pattern')
      pattern.setAttribute('id', HATCH_PATTERN_ID)
      pattern.setAttribute('width', '8')
      pattern.setAttribute('height', '8')
      pattern.setAttribute('patternTransform', 'rotate(45 0 0)')
      pattern.setAttribute('patternUnits', 'userSpaceOnUse')

      const bgRect = document.createElementNS('http://www.w3.org/2000/svg', 'rect')
      bgRect.setAttribute('width', '8')
      bgRect.setAttribute('height', '8')
      bgRect.setAttribute('fill', t.insufficient)

      const line = document.createElementNS('http://www.w3.org/2000/svg', 'line')
      line.setAttribute('x1', '0')
      line.setAttribute('y1', '0')
      line.setAttribute('x2', '0')
      line.setAttribute('y2', '8')
      line.setAttribute('stroke', t.insufficientStroke)
      line.setAttribute('stroke-width', '2')
      line.setAttribute('stroke-opacity', '0.55')

      pattern.appendChild(bgRect)
      pattern.appendChild(line)
      defs.appendChild(pattern)
    }
  }, [map, featuresKey])

  return null
}

function MapViewport({ center, zoom, recenterKey, features }) {
  const map = useMap()
  const lat = Number(center?.[0])
  const lng = Number(center?.[1])
  const boundsKey = useMemo(
    () => (features || []).map((f) => f?.properties?.h3_index || '').join(','),
    [features]
  )

  useEffect(() => {
    if (Array.isArray(features) && features.length > 0) {
      const coords = []
      for (const f of features) {
        const ring = f?.geometry?.coordinates?.[0]
        if (!Array.isArray(ring)) continue
        for (const pt of ring) {
          if (Array.isArray(pt) && pt.length >= 2) {
            const pLng = Number(pt[0])
            const pLat = Number(pt[1])
            if (Number.isFinite(pLat) && Number.isFinite(pLng)) {
              coords.push([pLat, pLng])
            }
          }
        }
      }
      if (coords.length > 0) {
        map.fitBounds(coords, { padding: [24, 24], maxZoom: 13, animate: false })
        return
      }
    }
    if (Number.isFinite(lat) && Number.isFinite(lng)) {
      map.setView([lat, lng], zoom, { animate: false })
    }
  }, [boundsKey, features, lat, lng, map, zoom, recenterKey])

  return null
}

export function EnvironmentalMap({
  center = [12.9716, 77.5946],
  zoom = 11,
  height = '100%',
  recenterKey,
  className,
  latitude = null,
  longitude = null,
  kRing = 1,
  hoursBack = 24,
  snapshotMode = false,
  snapshotCollectedAt = null,
  cells: cellsProp,
  selectedCells = [],
  onCellSelect = null,
}) {
  const [riskMetric, setRiskMetric] = useState('compound_stress')
  const [fetchState, setFetchState] = useState({
    key: null,
    features: [],
    error: null,
  })
  const [selectedCell, setSelectedCell] = useState(null)
  const [hotspots, setHotspots] = useState([])
  const [reloadTick, setReloadTick] = useState(0)
  const containerStyle = { height: typeof height === 'number' ? `${height}px` : height }

  const activeKey = Array.isArray(cellsProp)
    ? null
    : `${latitude ?? 'all'},${longitude ?? 'all'},${kRing},${hoursBack},${snapshotMode}#${reloadTick}`
  const loading = !Array.isArray(cellsProp) && fetchState.key !== activeKey
  const loadError = fetchState.key === activeKey ? fetchState.error : null

  useEffect(() => {
    if (Array.isArray(cellsProp)) return
    const controller = new AbortController()
    let active = true
    fetchGeoJsonCells({
      latitude,
      longitude,
      kRing,
      hoursBack,
      snapshot: snapshotMode,
      signal: controller.signal,
    })
      .then((res) => {
        if (active) {
          setFetchState({ key: activeKey, features: res.features || [], error: null })
        }
      })
      .catch((err) => {
        if (!active || err?.name === 'CanceledError' || err?.name === 'AbortError') return
        setFetchState({
          key: activeKey,
          features: [],
          error: err?.response?.data?.detail || err?.message || 'Unable to load H3 risk map.',
        })
      })
    fetchHotspots({ snapshot: snapshotMode }).then((hs) => {
      if (active && hs.ok) setHotspots(hs.hotspots || [])
    })
    return () => {
      active = false
      controller.abort()
    }
  }, [activeKey, cellsProp, latitude, longitude, kRing, hoursBack, snapshotMode])

  const features = useMemo(() => {
    if (Array.isArray(cellsProp)) {
      return cellsProp.map((c) => ({
        ...c.polygon,
        properties: {
          ...c.polygon?.properties,
          h3_index: c.h3_index,
          centre_lat: c.centre_lat,
          centre_lng: c.centre_lng,
          parameters: c.parameters,
          air_pollution_risk: c.air_pollution_risk,
          heat_stress_risk: c.heat_stress_risk,
          compound_stress: c.compound_stress,
          readiness_status: c.readiness_status,
          sources: c.sources,
          missing_reasons: c.missing_reasons,
          newest_ts: c.newest_ts,
          data_quality: c.data_quality,
          resolution: c.resolution,
        },
      }))
    }
    return fetchState.key === activeKey ? fetchState.features : []
  }, [cellsProp, fetchState, activeKey])

  const styleFn = useMemo(
    () => (feature) => {
      const props = feature.properties || {}
      const isSelected = selectedCells.includes(props.h3_index)
      const score = getScore(props, riskMetric)
      const isInsufficient = score == null || props.readiness_status === 'insufficient_data'
      const t = getPaletteTokens()

      if (riskMetric === 'none') {
        return {
          fillColor: t.insufficient,
          weight: isSelected ? 2.5 : 1,
          opacity: 0.7,
          color: t.textSecondary,
          fillOpacity: 0.12,
        }
      }

      if (isInsufficient) {
        return {
          fillColor: t.insufficient,
          weight: isSelected ? 2.5 : 1.5,
          opacity: 0.9,
          color: t.insufficientStroke,
          dashArray: '4 4',
          fillOpacity: isSelected ? 0.65 : 0.45,
        }
      }

      return {
        fillColor: scoreColor(score),
        weight: isSelected ? 2.5 : 1.5,
        opacity: 1,
        color: t.textPrimary,
        fillOpacity: isSelected ? 0.85 : 0.65,
      }
    },
    [riskMetric, selectedCells]
  )

  const onEachFeature = useCallback(
    (feature, layer) => {
      const props = feature.properties || {}
      const air = props.air_pollution_risk?.overall_score
      const heat = props.heat_stress_risk?.overall_score
      const csi = props.compound_stress?.csi
      const readiness = props.readiness_status || 'insufficient_data'
      const score = getScore(props, riskMetric)
      const isInsufficient = score == null || readiness === 'insufficient_data'

      if (isInsufficient && riskMetric !== 'none') {
        layer.on('add', () => {
          const el = layer.getElement?.()
          if (el) el.setAttribute('fill', `url(#${HATCH_PATTERN_ID})`)
        })
      }

      const t = getPaletteTokens()
      const tooltipHtml = `
        <div style="min-width:170px;font-size:11px;line-height:1.4;color:${t.textPrimary};">
          <div style="font-family:monospace;font-weight:600;">${props.h3_index || ''}</div>
          <div style="color:${t.textSecondary};">Status: ${readiness.replace('_', ' ')}</div>
          <div style="margin-top:4px;">
            Air: <b>${air != null ? `${Number(air).toFixed(1)} (${scoreLabel(air)})` : 'N/A'}</b> ·
            Heat: <b>${heat != null ? `${Number(heat).toFixed(1)} (${scoreLabel(heat)})` : 'N/A'}</b> ·
            CSI: <b>${csi != null ? `${Number(csi).toFixed(1)} (${scoreLabel(csi)})` : 'N/A'}</b>
          </div>
          <div style="color:${t.textSecondary};margin-top:2px;">Click for details</div>
        </div>
      `
      layer.bindTooltip(tooltipHtml, { permanent: false, direction: 'top', offset: [0, -8] })
      layer.on('click', () => {
        if (onCellSelect) {
          onCellSelect(props.h3_index)
        } else {
          setSelectedCell(props)
        }
      })
    },
    [onCellSelect, riskMetric]
  )

  const validFeatures = useMemo(
    () =>
      features.filter(
        (f) =>
          f &&
          f.geometry &&
          Array.isArray(f.geometry.coordinates) &&
          f.geometry.coordinates.length > 0
      ),
    [features]
  )

  const validHotspots = useMemo(
    () =>
      hotspots.filter(
        (h) =>
          h &&
          h.centre_lat != null &&
          h.centre_lng != null &&
          Number.isFinite(Number(h.centre_lat)) &&
          Number.isFinite(Number(h.centre_lng))
      ),
    [hotspots]
  )

  const safeCenter = useMemo(() => {
    const lat = Number(center?.[0])
    const lng = Number(center?.[1])
    if (Number.isFinite(lat) && Number.isFinite(lng)) return [lat, lng]
    return [12.9716, 77.5946]
  }, [center])

  const geoJsonKey = `${riskMetric}-${latitude}-${longitude}-${kRing}-${hoursBack}-${reloadTick}-${validFeatures.length}-${selectedCells.join(',')}`

  if (loading && validFeatures.length === 0) {
    return (
      <div
        className={cn('relative w-full rounded-xl border border-border-subtle overflow-hidden bg-surface p-6', className)}
        style={containerStyle}
      >
        <div className="flex h-full flex-col justify-between gap-4">
          <div className="flex items-center gap-2 text-xs text-text-secondary">
            <Hexagon className="w-4 h-4 animate-spin text-text-primary" />
            <span>Loading H3 environmental risk cells…</span>
          </div>
          <SkeletonLoader rows={6} height="h-12" />
          <div className="h-4 w-48 rounded bg-accent-light animate-pulse" />
        </div>
      </div>
    )
  }

  const tokens = getPaletteTokens()

  return (
    <div
      className={cn('relative w-full rounded-xl border border-border-subtle overflow-hidden bg-surface shadow-card', className)}
      style={containerStyle}
    >
      <MapContainer
        center={safeCenter}
        zoom={zoom}
        style={{ height: '100%', width: '100%' }}
        scrollWheelZoom={false}
        aria-label="Environmental risk map with H3 hexagonal overlay"
      >
        <MapViewport center={safeCenter} zoom={zoom} recenterKey={recenterKey} features={validFeatures} />
        <HatchPatternInjector featuresKey={geoJsonKey} />
        <TileLayer
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap</a> contributors'
        />
        {validFeatures.length > 0 && (
          <GeoJSON
            key={geoJsonKey}
            data={{
              type: 'FeatureCollection',
              features: validFeatures,
            }}
            style={styleFn}
            onEachFeature={onEachFeature}
          />
        )}
        {validHotspots.length > 0 && (
          <GeoJSON
            key={`hotspots-${validHotspots.length}`}
            data={{
              type: 'FeatureCollection',
              features: validHotspots.map((h) => ({
                type: 'Feature',
                geometry: {
                  type: 'Point',
                  coordinates: [Number(h.centre_lng), Number(h.centre_lat)],
                },
                properties: { metric: h.metric, score: h.score },
              })),
            }}
            pointToLayer={(_feature, latlng) =>
              L.circleMarker(latlng, {
                radius: 7,
                fillColor: tokens.veryHigh,
                color: tokens.textPrimary,
                weight: 2,
                fillOpacity: 0.9,
              })
            }
          />
        )}
      </MapContainer>

      <div className="absolute top-3 left-14 z-[400] flex flex-col gap-2">
        <div className="flex items-center gap-2 bg-surface/95 backdrop-blur-sm px-3 py-2 rounded-xl border border-border-subtle shadow-panel">
          <span className="text-xs font-semibold text-text-primary">Risk Layer:</span>
          <select
            value={riskMetric}
            onChange={(e) => setRiskMetric(e.target.value)}
            className="min-h-[36px] bg-background border border-border-muted rounded-lg px-2 py-1 text-xs text-text-primary"
            aria-label="Select risk metric"
          >
            <option value="compound_stress">Compound Stress (CSI)</option>
            <option value="air_pollution">Air Pollution Risk</option>
            <option value="heat_stress">Heat Stress Risk</option>
            <option value="none">None (base map)</option>
          </select>
        </div>

        {loadError && (
          <div className="flex items-center gap-2 bg-risk-very-high-tint px-3 py-2 rounded-xl border border-risk-very-high-alt shadow-panel text-xs text-risk-very-high-tint-text">
            <AlertCircle className="w-3.5 h-3.5 shrink-0" />
            <span>{loadError}</span>
            <button
              type="button"
              onClick={() => setReloadTick((t) => t + 1)}
              className="ml-1 min-h-[32px] inline-flex items-center gap-1 rounded border border-text-primary px-2 py-0.5 text-[11px] font-medium text-text-primary hover:bg-accent-light"
            >
              <RefreshCw className="w-3 h-3" />
              Retry
            </button>
          </div>
        )}

        {!loading && !loadError && validFeatures.length === 0 && (
          <div className="flex items-center gap-2 bg-surface/95 backdrop-blur-sm px-3 py-2 rounded-xl border border-border-subtle shadow-panel text-xs text-text-primary">
            <Info className="w-3.5 h-3.5 shrink-0 text-text-secondary" />
            <span>No stored H3 cells with observations found near this location yet.</span>
          </div>
        )}
      </div>

      <Legend riskMetric={riskMetric} />

      {selectedCell && (
        <CellDetailPanel
          cell={selectedCell}
          snapshotMode={snapshotMode}
          snapshotCollectedAt={snapshotCollectedAt}
          onClose={() => setSelectedCell(null)}
        />
      )}
    </div>
  )
}

export default EnvironmentalMap
