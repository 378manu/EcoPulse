import { useState, useEffect, useMemo } from 'react'
import { MapContainer, TileLayer, GeoJSON, useMap } from 'react-leaflet'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { cn } from '@/utils/cn'
import { X, Hexagon, AlertTriangle, Info } from 'lucide-react'
import { RISK_METRICS, scoreColor, fetchRiskCells, fetchHotspots } from '@/lib/riskService'

function getScore(props, metric) {
  if (!props) return null
  if (metric === 'air_pollution') return props.air_pollution_risk?.overall_score
  if (metric === 'heat_stress') return props.heat_stress_risk?.overall_score
  if (metric === 'compound_stress') return props.compound_stress?.csi
  return null
}

function CellDetailPanel({ cell, onClose }) {
  if (!cell) return null

  const air = cell.air_pollution_risk
  const heat = cell.heat_stress_risk
  const csi = cell.compound_stress
  const quality = cell.data_quality || {}

  const airScore = air?.overall_score
  const heatScore = heat?.overall_score
  const csiScore = csi?.csi

  return (
    <div className="fixed right-0 top-0 bottom-0 z-30 w-full md:w-96 lg:w-[420px] flex flex-col bg-surface/98 backdrop-blur-md border-l border-border shadow-xl animate-slide-in">
      <div className="flex items-center justify-between p-4 border-b border-border">
        <h3 className="font-semibold text-mist flex items-center gap-2">
          <Hexagon className="w-5 h-5" />
          Cell {cell.h3_index?.slice(0, 8)}...
        </h3>
        <button onClick={onClose} className="p-1 rounded hover:bg-surface-2 transition-colors" aria-label="Close">
          <X className="w-5 h-5 text-muted" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        <div className="grid grid-cols-3 gap-2 text-center">
          <div className="rounded-lg border border-border-soft p-3">
            <p className="text-[10px] text-muted-soft uppercase tracking-wide">Air Risk</p>
            <p className="text-2xl font-bold text-emerald-400">{airScore != null ? airScore.toFixed(1) : '—'}</p>
          </div>
          <div className="rounded-lg border border-border-soft p-3">
            <p className="text-[10px] text-muted-soft uppercase tracking-wide">Heat Risk</p>
            <p className="text-2xl font-bold text-amber-400">{heatScore != null ? heatScore.toFixed(1) : '—'}</p>
          </div>
          <div className="rounded-lg border border-border-soft p-3">
            <p className="text-[10px] text-muted-soft uppercase tracking-wide">CSI</p>
            <p className="text-2xl font-bold text-violet-400">{csiScore != null ? csiScore.toFixed(1) : '—'}</p>
          </div>
        </div>

        <div className="rounded-lg border border-border-soft bg-surface-2 p-3 space-y-2">
          <p className="text-xs font-medium text-mist">Cell Info</p>
          <div className="grid grid-cols-2 gap-1 text-xs text-muted-soft">
            <span>H3 Index</span><span className="font-mono text-mist break-all">{cell.h3_index}</span>
            <span>Resolution</span><span>{cell.resolution}</span>
            <span>Centre</span><span>{cell.centre_lat?.toFixed(5)}, {cell.centre_lng?.toFixed(5)}</span>
            <span>Observations</span><span>{quality.total_observations ?? 0}</span>
            <span>Parameters</span><span>{(quality.parameters || []).length}</span>
          </div>
        </div>

        {air && air.overall_score != null && (
          <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3 space-y-2">
            <p className="text-xs font-medium text-emerald-400">Air Pollution Risk Details</p>
            <p className="text-xs text-muted-soft">Overall: <span className="text-mist">{air.overall_score.toFixed(1)}</span> (Highest: {air.highest_contributor ?? '—'})</p>
            <p className="text-xs text-muted-soft">Missing pollutants: {air.missing_count ?? 0}</p>
            <div className="flex flex-wrap gap-1">
              {Object.entries(air.per_parameter || {}).map(([k, v]) => (
                <span key={k} className="px-2 py-0.5 rounded text-[10px] bg-surface-3 text-mist-soft border border-border-soft">
                  {k}: {v.score_0_100?.toFixed(1)}
                </span>
              ))}
            </div>
          </div>
        )}

        {heat && heat.overall_score != null && (
          <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 space-y-2">
            <p className="text-xs font-medium text-amber-400">Heat Stress Risk Details</p>
            <p className="text-xs text-muted-soft">Overall: <span className="text-mist">{heat.overall_score.toFixed(1)}</span></p>
            <p className="text-xs text-muted-soft">Valid params: {heat.valid_param_count ?? 0}/4, Missing: {heat.missing_params?.join(', ') || 'none'}</p>
            <div className="flex flex-wrap gap-1">
              {Object.entries(heat.per_parameter || {}).map(([k, v]) => (
                <span key={k} className="px-2 py-0.5 rounded text-[10px] bg-surface-3 text-mist-soft border border-border-soft">
                  {k}: {v.value} {v.unit} {' '}{v.stress_flag ? '⚠' : ''}
                </span>
              ))}
            </div>
          </div>
        )}

        {csi && csi.csi != null && (
          <div className="rounded-lg border border-violet-500/30 bg-violet-500/10 p-3 space-y-2">
            <p className="text-xs font-medium text-violet-400">Compound Stress Index (CSI)</p>
            <p className="text-xs text-muted-soft">CSI: <span className="text-mist">{csi.csi.toFixed(1)}</span> — Category: <span className="font-medium capitalize">{csi.category?.toLowerCase() || '—'}</span></p>
            <p className="text-xs text-muted-soft">Formula: {csi.formula || '0.5 × Air + 0.5 × Heat'}</p>
            <p className="text-[10px] text-muted italic">Prototype index — not an official score</p>
          </div>
        )}

        {(air && air.overall_score == null && !heat) || (!air && !heat) ? (
          <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-300 flex items-center gap-2">
            <Info className="w-4 h-4 flex-shrink-0" />
            <span>Insufficient data for risk scores. Air pollutants (PM2.5, NO₂, etc.) and/or heat parameters may be missing for this cell.</span>
          </div>
        ) : null}
      </div>
    </div>
  )
}

function Legend({ riskMetric }) {
  const metric = RISK_METRICS[riskMetric] || RISK_METRICS.none
  if (!metric.colorField) return null

  return (
    <div className="absolute bottom-3 left-3 z-10 bg-surface/95 backdrop-blur-sm px-3 py-2.5 rounded border border-border shadow-lg min-w-[160px]">
      <p className="font-semibold text-xs text-mist mb-2 flex items-center gap-1.5">
        <Hexagon className="w-3.5 h-3.5" />
        {metric.label}
      </p>
      <div className="space-y-1.5">
        {metric.legend.map((l, i) => (
          <div key={i} className="flex items-center gap-2 text-xs text-muted-soft">
            <div className="w-4 h-4 rounded border border-border-soft" style={{ backgroundColor: l.color }} />
            <span>{l.label}</span>
          </div>
        ))}
      </div>
    </div>
  )
}

function MapViewport({ center, zoom, recenterKey }) {
  const map = useMap()
  const [latitude, longitude] = center

  useEffect(() => {
    map.setView([latitude, longitude], zoom, { animate: false })
  }, [latitude, longitude, map, zoom, recenterKey])

  return null
}

export function EnvironmentalMap({
  center = [12.9716, 77.5946],
  zoom = 11,
  height = '100%',
  recenterKey,
  className,
  cells: cellsProp,
  selectedCells = [],
  onCellSelect = null,
}) {
  const [riskMetric, setRiskMetric] = useState('heat_stress')
  const [cells, setCells] = useState(() => (Array.isArray(cellsProp) ? cellsProp : []))
  const [loading, setLoading] = useState(!Array.isArray(cellsProp))
  const [selectedCell, setSelectedCell] = useState(null)
  const [hotspots, setHotspots] = useState([])
  const [sampleMode, setSampleMode] = useState(false)
  const containerStyle = { height: typeof height === 'number' ? `${height}px` : height }

  useEffect(() => {
    if (Array.isArray(cellsProp)) return
    let mounted = true
    async function load() {
      setLoading(true)
      const { cells: c, sample } = await fetchRiskCells()
      if (mounted) {
        setCells(c || [])
        setSampleMode(!!sample)
      }
      const { hotspots: h } = await fetchHotspots()
      if (mounted) setHotspots(h || [])
      setLoading(false)
    }
    load()
    return () => { mounted = false }
  }, [cellsProp])

const styleFn = useMemo(() => (feature) => {
    const props = feature.properties || {}
    const isSelected = selectedCells.includes(props.h3_index)
    const score = getScore(props, riskMetric)
    if (isSelected) {
      return {
        fillColor: score != null ? scoreColor(score) : '#9ca3af',
        weight: 2.5,
        opacity: 1,
        color: '#1d2c25',
        fillOpacity: score != null ? 0.9 : 0.5,
      }
    }
    return {
      fillColor: score != null ? scoreColor(score) : '#9ca3af',
      weight: 1.5,
      opacity: 1,
      color: '#1d2c25',
      fillOpacity: score != null ? 0.55 : 0.15,
    }
  }, [riskMetric, selectedCells])

  const onEachFeature = (feature, layer) => {
    const props = feature.properties || {}
    const air = props.air_pollution_risk?.overall_score
    const heat = props.heat_stress_risk?.overall_score
    const csi = props.compound_stress?.csi

    layer.bindTooltip(() => (
      <div className="p-2 min-w-[180px]">
        <p className="font-mono text-xs text-mist">{props.h3_index}</p>
        <p className="text-xs text-muted-soft">Centre: {props.centre_lat?.toFixed(4)}, {props.centre_lng?.toFixed(4)}</p>
        <div className="mt-1 grid grid-cols-3 gap-1 text-center text-[10px]">
          <div><span className="text-muted">Air</span><br/><span className="font-medium text-emerald-400">{air != null ? air.toFixed(1) : '—'}</span></div>
          <div><span className="text-muted">Heat</span><br/><span className="font-medium text-amber-400">{heat != null ? heat.toFixed(1) : '—'}</span></div>
          <div><span className="text-muted">CSI</span><br/><span className="font-medium text-violet-400">{csi != null ? csi.toFixed(1) : '—'}</span></div>
        </div>
        <p className="text-[10px] text-muted-soft mt-1">Click for details</p>
      </div>
    ), { permanent: false, direction: 'top', offset: [0, -10] })
    layer.on('click', () => {
    if (onCellSelect) {
      onCellSelect(props.h3_index)
    } else {
      setSelectedCell(props)
    }
  })
  }

  if (loading) {
    return (
      <div className={cn('relative w-full rounded-xl border border-border overflow-hidden', className)} style={containerStyle}>
        <div className="absolute inset-0 flex items-center justify-center bg-surface">
          <div className="text-center text-muted">
            <Hexagon className="w-10 h-10 mx-auto mb-2 animate-spin text-emerald-500" />
            <p>Loading environmental risk data…</p>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className={cn('relative w-full rounded-xl border border-border overflow-hidden', className)} style={containerStyle}>
      <MapContainer
        center={center}
        zoom={zoom}
        style={{ height: '100%', width: '100%' }}
        scrollWheelZoom={false}
        aria-label="Environmental risk map with H3 hexagonal overlay"
      >
        <MapViewport center={center} zoom={zoom} recenterKey={recenterKey} />
        <TileLayer
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap</a> contributors'
        />
        {cells.length > 0 && (
          <GeoJSON
            data={{
              type: 'FeatureCollection',
              features: cells.map((c) => ({
                ...c.polygon,
                properties: {
                  ...c.polygon.properties,
                  h3_index: c.h3_index,
                  centre_lat: c.centre_lat,
                  centre_lng: c.centre_lng,
                  air_pollution_risk: c.air_pollution_risk,
                  heat_stress_risk: c.heat_stress_risk,
                  compound_stress: c.compound_stress,
                  data_quality: c.data_quality,
                  resolution: c.resolution,
                },
              })),
            }}
            style={styleFn}
            onEachFeature={onEachFeature}
          />
        )}
        {hotspots.length > 0 && (
          <GeoJSON
            data={{ type: 'FeatureCollection', features: hotspots.map(h => ({
              type: 'Feature',
              geometry: { type: 'Point', coordinates: [h.centre_lng, h.centre_lat] },
              properties: { metric: h.metric, score: h.score }
            })) }}
            pointToLayer={(feature, latlng) => L.circleMarker(latlng, {
              radius: 8,
              fillColor: '#ef4444',
              color: '#fff',
              weight: 2,
              fillOpacity: 0.9,
            })}
          />
        )}
      </MapContainer>

      <div className="absolute top-3 left-3 z-10 flex flex-col gap-2">
        <div className="flex items-center gap-2 bg-surface/90 backdrop-blur-sm px-3 py-2 rounded border border-border shadow-lg">
          <span className="text-xs font-medium text-mist">Risk Metric:</span>
          <select
            value={riskMetric}
            onChange={(e) => setRiskMetric(e.target.value)}
            className="bg-surface-2 border border-border-soft rounded px-2 py-1 text-sm text-mist focus:outline-none focus:ring-1 focus:ring-emerald-500"
            aria-label="Select risk metric"
          >
            <option value="none">None (base map)</option>
            <option value="air_pollution">Air Pollution Risk</option>
            <option value="heat_stress">Heat Stress Risk</option>
            <option value="compound_stress">Compound Stress (CSI)</option>
          </select>
        </div>

        {sampleMode && (
          <div className="flex items-center gap-1 bg-surface/90 backdrop-blur-sm px-3 py-2 rounded border border-border shadow-lg text-xs text-amber-300">
            <AlertTriangle className="w-3 h-3" />
            <span>Demo data (API unavailable)</span>
          </div>
        )}

        <Legend riskMetric={riskMetric} />
      </div>

      {selectedCell && (
        <CellDetailPanel cell={selectedCell} onClose={() => setSelectedCell(null)} />
      )}
    </div>
  )
}

export default EnvironmentalMap