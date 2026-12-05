import { useState, useEffect, useMemo, useCallback } from 'react'
import { MapContainer, TileLayer, GeoJSON, useMap } from 'react-leaflet'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { cn } from '@/utils/cn'
import { X, Hexagon, Info, AlertCircle, RefreshCw, Database, Clock } from 'lucide-react'
import { RISK_METRICS, scoreColor, fetchGeoJsonCells, fetchHotspots } from '@/lib/riskService'
import { SkeletonLoader } from '@/components/common/SkeletonLoader'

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
        cls: 'border-emerald-subtle bg-emerald-subtle text-emerald-soft',
      }
    case 'partial':
      return {
        label: 'Partial data',
        cls: 'border-amber-soft bg-amber-soft text-amber',
      }
    default:
      return {
        label: 'Insufficient data',
        cls: 'border-border-soft bg-surface-3 text-muted-soft',
      }
  }
}

function CellDetailPanel({ cell, onClose }) {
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

  return (
    <div className="fixed right-0 top-0 bottom-0 z-50 w-full md:w-96 lg:w-[420px] flex flex-col bg-surface/98 backdrop-blur-md border-l border-border shadow-xl">
      <div className="flex items-center justify-between p-4 border-b border-border">
        <div className="flex items-center gap-2 min-w-0">
          <Hexagon className="w-5 h-5 text-emerald-soft shrink-0" />
          <div className="min-w-0">
            <h3 className="font-semibold text-sm text-mist truncate">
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
          className="p-1.5 rounded hover:bg-surface-2 transition-colors"
          aria-label="Close cell details"
        >
          <X className="w-5 h-5 text-muted" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        <div className="grid grid-cols-3 gap-2 text-center">
          <div className="rounded-lg border border-border-soft p-3">
            <p className="text-[10px] text-muted-soft uppercase tracking-wide">Air Risk</p>
            <p className="text-xl font-bold text-emerald-400">
              {airScore != null ? Number(airScore).toFixed(1) : 'N/A'}
            </p>
          </div>
          <div className="rounded-lg border border-border-soft p-3">
            <p className="text-[10px] text-muted-soft uppercase tracking-wide">Heat Risk</p>
            <p className="text-xl font-bold text-amber-400">
              {heatScore != null ? Number(heatScore).toFixed(1) : 'N/A'}
            </p>
          </div>
          <div className="rounded-lg border border-border-soft p-3">
            <p className="text-[10px] text-muted-soft uppercase tracking-wide">CSI</p>
            <p className="text-xl font-bold text-violet-400">
              {csiScore != null ? Number(csiScore).toFixed(1) : 'N/A'}
            </p>
          </div>
        </div>

        <div className="rounded-lg border border-border-soft bg-surface-2 p-3 space-y-2">
          <p className="text-xs font-medium text-mist">Cell Metadata</p>
          <div className="grid grid-cols-2 gap-1 text-xs text-muted-soft">
            <span>H3 Index</span>
            <span className="font-mono text-mist break-all">{cell.h3_index}</span>
            <span>Resolution</span>
            <span>{cell.resolution}</span>
            <span>Centre</span>
            <span>
              {cell.centre_lat?.toFixed(5)}, {cell.centre_lng?.toFixed(5)}
            </span>
            <span>Observations</span>
            <span>{quality.total_observations ?? 0}</span>
            <span>Parameters</span>
            <span>{(quality.parameters || []).length}</span>
          </div>
          {cell.newest_ts && (
            <p className="text-[11px] text-muted-soft flex items-center gap-1 pt-1 border-t border-border-soft">
              <Clock className="w-3 h-3 shrink-0" />
              <span>Latest observation: {new Date(cell.newest_ts).toLocaleString()}</span>
            </p>
          )}
        </div>

        {/* Sources & measurement types */}
        <div className="rounded-lg border border-border-soft bg-surface-2 p-3 space-y-2">
          <p className="text-xs font-medium text-mist flex items-center gap-1.5">
            <Database className="w-3.5 h-3.5 text-emerald-soft" />
            Data Sources &amp; Measurement Type
          </p>
          {sources.length === 0 ? (
            <p className="text-xs text-muted-soft">Not available — no recorded sources in cell.</p>
          ) : (
            <div className="flex flex-wrap gap-1.5">
              {sources.map((src, idx) => (
                <span
                  key={`${src.source_id}-${src.measurement_type}-${idx}`}
                  className="inline-flex items-center gap-1 rounded border border-border-soft bg-surface-3 px-2 py-1 text-[11px] text-mist-soft"
                >
                  <span className="font-medium">{src.provider}</span>
                  <span className="text-[10px] font-mono text-amber">[{src.measurement_type}]</span>
                </span>
              ))}
            </div>
          )}
        </div>

        {/* Aggregated parameter values */}
        {Object.keys(parameters).length > 0 && (
          <div className="rounded-lg border border-border-soft bg-surface-2 p-3 space-y-2">
            <p className="text-xs font-medium text-mist">Aggregated Parameter Means</p>
            <div className="grid grid-cols-2 gap-2">
              {Object.entries(parameters).map(([pName, pVal]) => (
                <div
                  key={pName}
                  className="rounded border border-border-soft bg-surface-3 px-2.5 py-1.5 text-xs"
                >
                  <span className="text-muted-soft block text-[10px]">{pName}</span>
                  <span className="font-semibold text-mist">
                    {pVal.mean != null ? Number(pVal.mean).toFixed(2) : 'N/A'}{' '}
                    {pVal.units?.[0] && pVal.units[0] !== 'dimensionless' ? pVal.units[0] : ''}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {air && air.overall_score != null && (
          <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3 space-y-2">
            <p className="text-xs font-medium text-emerald-400">Air Pollution Risk Details</p>
            <p className="text-xs text-muted-soft">
              Overall: <span className="text-mist">{Number(air.overall_score).toFixed(1)}</span>{' '}
              (Highest: {air.highest_contributor ?? '—'})
            </p>
            <p className="text-xs text-muted-soft">Missing pollutants: {air.missing_count ?? 0}</p>
            <div className="flex flex-wrap gap-1">
              {Object.entries(air.per_parameter || {}).map(([k, v]) => (
                <span
                  key={k}
                  className="px-2 py-0.5 rounded text-[10px] bg-surface-3 text-mist-soft border border-border-soft"
                >
                  {k}: {v.score_0_100?.toFixed(1)}
                </span>
              ))}
            </div>
          </div>
        )}

        {heat && heat.overall_score != null && (
          <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 space-y-2">
            <p className="text-xs font-medium text-amber-400">Heat Stress Risk Details</p>
            <p className="text-xs text-muted-soft">
              Overall: <span className="text-mist">{Number(heat.overall_score).toFixed(1)}</span>
            </p>
            <p className="text-xs text-muted-soft">
              Valid params: {heat.valid_param_count ?? 0}/4, Missing:{' '}
              {heat.missing_params?.join(', ') || 'none'}
            </p>
            <div className="flex flex-wrap gap-1">
              {Object.entries(heat.per_parameter || {}).map(([k, v]) => (
                <span
                  key={k}
                  className="px-2 py-0.5 rounded text-[10px] bg-surface-3 text-mist-soft border border-border-soft"
                >
                  {k}: {v.value} {v.unit} {v.stress_flag ? '⚠' : ''}
                </span>
              ))}
            </div>
          </div>
        )}

        {csi && csi.csi != null && (
          <div className="rounded-lg border border-violet-500/30 bg-violet-500/10 p-3 space-y-1.5">
            <p className="text-xs font-medium text-violet-400">Combined Stress Index (CSI)</p>
            <p className="text-xs text-muted-soft">
              CSI: <span className="text-mist font-semibold">{Number(csi.csi).toFixed(1)}</span> —{' '}
              <span className="font-medium capitalize">{csi.category?.toLowerCase() || '—'}</span>
            </p>
            <p className="text-[11px] text-muted-soft">
              Formula: {csi.formula || '0.5 × Air + 0.5 × Heat'} ({csi.methodology_version || 'csi-prototype-v1'})
            </p>
            <p className="text-[10px] text-amber italic">
              {csi.label || 'Prototype index. Not a validated or medical score.'}
            </p>
          </div>
        )}

        {missingReasons.length > 0 && (
          <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 space-y-1.5 text-xs text-amber-200">
            <p className="font-medium flex items-center gap-1.5">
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
    <div className="absolute bottom-3 left-3 z-[400] bg-surface/95 backdrop-blur-sm px-3 py-2.5 rounded border border-border shadow-lg min-w-[165px]">
      <p className="font-semibold text-xs text-mist mb-2 flex items-center gap-1.5">
        <Hexagon className="w-3.5 h-3.5 text-emerald-soft" />
        {metric.label}
      </p>
      <div className="space-y-1">
        {metric.legend.map((l, i) => (
          <div key={i} className="flex items-center gap-2 text-[11px] text-muted-soft">
            <div
              className="w-3.5 h-3.5 rounded border border-border-soft shrink-0"
              style={{ backgroundColor: l.color }}
            />
            <span>{l.label}</span>
          </div>
        ))}
      </div>
    </div>
  )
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
    : `${latitude ?? 'all'},${longitude ?? 'all'},${kRing},${hoursBack}#${reloadTick}`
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
    fetchHotspots().then((hs) => {
      if (active && hs.ok) setHotspots(hs.hotspots || [])
    })
    return () => {
      active = false
      controller.abort()
    }
  }, [activeKey, cellsProp, latitude, longitude, kRing, hoursBack])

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

      if (riskMetric === 'none') {
        return {
          fillColor: '#94a3b8',
          weight: isSelected ? 2.5 : 1,
          opacity: 0.7,
          color: '#334155',
          fillOpacity: 0.08,
        }
      }

      if (isInsufficient) {
        return {
          fillColor: '#64748b',
          weight: isSelected ? 2.5 : 1.5,
          opacity: 0.85,
          color: '#475569',
          dashArray: '4 4',
          fillOpacity: isSelected ? 0.45 : 0.2,
        }
      }

      return {
        fillColor: scoreColor(score),
        weight: isSelected ? 2.5 : 1.5,
        opacity: 1,
        color: '#1d2c25',
        fillOpacity: isSelected ? 0.85 : 0.55,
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

      const tooltipHtml = `
        <div style="min-width:170px;font-size:11px;line-height:1.4;">
          <div style="font-family:monospace;font-weight:600;">${props.h3_index || ''}</div>
          <div style="color:#94a3b8;">Status: ${readiness.replace('_', ' ')}</div>
          <div style="margin-top:4px;">
            Air: <b>${air != null ? Number(air).toFixed(1) : 'N/A'}</b> ·
            Heat: <b>${heat != null ? Number(heat).toFixed(1) : 'N/A'}</b> ·
            CSI: <b>${csi != null ? Number(csi).toFixed(1) : 'N/A'}</b>
          </div>
          <div style="color:#94a3b8;margin-top:2px;">Click for details</div>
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
    [onCellSelect]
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
        className={cn('relative w-full rounded-xl border border-border overflow-hidden bg-surface p-6', className)}
        style={containerStyle}
      >
        <div className="flex h-full flex-col justify-between gap-4">
          <div className="flex items-center gap-2 text-xs text-muted">
            <Hexagon className="w-4 h-4 animate-spin text-emerald-500" />
            <span>Loading H3 environmental risk cells…</span>
          </div>
          <SkeletonLoader rows={6} height="h-12" />
          <div className="h-4 w-48 rounded bg-surface-2 animate-pulse" />
        </div>
      </div>
    )
  }

  return (
    <div
      className={cn('relative w-full rounded-xl border border-border overflow-hidden', className)}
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
                fillColor: '#ef4444',
                color: '#fff',
                weight: 2,
                fillOpacity: 0.9,
              })
            }
          />
        )}
      </MapContainer>

      <div className="absolute top-3 left-14 z-[400] flex flex-col gap-2">
        <div className="flex items-center gap-2 bg-surface/90 backdrop-blur-sm px-3 py-2 rounded border border-border shadow-lg">
          <span className="text-xs font-medium text-mist">Risk Layer:</span>
          <select
            value={riskMetric}
            onChange={(e) => setRiskMetric(e.target.value)}
            className="bg-surface-2 border border-border-soft rounded px-2 py-1 text-xs text-mist focus:outline-none focus:ring-1 focus:ring-emerald-500"
            aria-label="Select risk metric"
          >
            <option value="compound_stress">Compound Stress (CSI)</option>
            <option value="air_pollution">Air Pollution Risk</option>
            <option value="heat_stress">Heat Stress Risk</option>
            <option value="none">None (base map)</option>
          </select>
        </div>

        {loadError && (
          <div className="flex items-center gap-2 bg-surface/95 backdrop-blur-sm px-3 py-2 rounded border border-rose-soft shadow-lg text-xs text-rose">
            <AlertCircle className="w-3.5 h-3.5 shrink-0" />
            <span>{loadError}</span>
            <button
              type="button"
              onClick={() => setReloadTick((t) => t + 1)}
              className="ml-1 inline-flex items-center gap-1 rounded border border-border-soft px-1.5 py-0.5 text-[10px] text-mist hover:bg-surface-2"
            >
              <RefreshCw className="w-3 h-3" />
              Retry
            </button>
          </div>
        )}

        {!loading && !loadError && validFeatures.length === 0 && (
          <div className="flex items-center gap-2 bg-surface/95 backdrop-blur-sm px-3 py-2 rounded border border-border-soft shadow-lg text-xs text-mist">
            <Info className="w-3.5 h-3.5 shrink-0 text-amber" />
            <span>No stored H3 cells with observations found near this location yet.</span>
          </div>
        )}
      </div>

      <Legend riskMetric={riskMetric} />

      {selectedCell && (
        <CellDetailPanel cell={selectedCell} onClose={() => setSelectedCell(null)} />
      )}
    </div>
  )
}

export default EnvironmentalMap
