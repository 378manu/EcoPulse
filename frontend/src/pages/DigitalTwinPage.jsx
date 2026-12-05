/**
 * Digital Twin dashboard foundation (Phase 6.4 Step 2).
 *
 * Professional environmental decision-intelligence dashboard built on the
 * existing EcoPulse theme and the shared simulationService.
 *
 * Data integrity rules enforced here:
 * - Only real backend values are shown. Null / missing values render
 *   "Not available" — never zero, never fabricated.
 * - CSI is NEVER computed in the frontend. It is only read from
 *   baseline_risk.compound_stress.csi (or simulated_risk) when the backend
 *   provides it.
 * - Readiness states (BASELINE_AVAILABLE / PARTIAL_BASELINE / NO_BASELINE)
 *   are displayed verbatim from the backend and never upgraded.
 * - Scenario execution is prepared but NOT executed in this milestone; the
 *   UI only reflects confirmed backend runs.
 */

import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import {
  Hexagon,
  Droplets,
  Thermometer,
  Gauge,
  Plus,
  Leaf,
  Layers,
  AlertCircle,
  ListChecks,
} from 'lucide-react'

import { SectionTitle } from '@/components/common/SectionTitle'
import { Card, CardContent } from '@/components/common/Card'
import { Badge } from '@/components/common/Badge'
import { EmptyState } from '@/components/common/EmptyState'
import { ErrorState } from '@/components/common/ErrorState'
import { LoadingState } from '@/components/common/LoadingState'
import { EnvironmentalMap } from '@/components/maps/EnvironmentalMap'
import { fetchRiskCells } from '@/lib/riskService'
import { createScenario, getScenarios, getScenarioRuns, getRunCells, SimulationApiError } from '@/lib/simulationService'

// Exact backend intervention enum strings (backend/app/models/simulation.py).
const INTERVENTION_TYPES = [
  { value: 'tree_canopy', label: 'Tree canopy', icon: Leaf },
  { value: 'cool_pavement', label: 'Cool pavement', icon: Layers },
  { value: 'traffic_reduction', label: 'Traffic reduction', icon: AlertCircle },
]

const READINESS_META = {
  baseline_available: { label: 'Baseline available', variant: 'emerald' },
  partial_baseline: { label: 'Partial baseline', variant: 'amber' },
  no_baseline: { label: 'No baseline', variant: 'subtle' },
}

function formatValue(value, unit) {
  if (value === null || value === undefined) return { display: 'Not available', unit: null }
  if (typeof value === 'number' && Number.isFinite(value)) {
    return { display: value.toFixed(1), unit: unit ?? null }
  }
  return { display: String(value), unit: unit ?? null }
}

function KpiCard({ title, score, unit, icon: Icon, readiness }) {
  const { display, unit: resolvedUnit } = formatValue(score, unit)
  const unavailable = display === 'Not available'

  return (
    <Card className="group flex flex-col justify-between" padded hover borderGradient>
      <div className="flex items-start justify-between gap-3">
        <div className="flex flex-col gap-1">
          <p className="text-xs text-muted font-medium uppercase tracking-wider">{title}</p>
          <div className="flex items-baseline gap-1">
            <span className={`text-xl font-bold ${unavailable ? 'text-muted-soft' : 'text-mist'}`}>
              {display}
            </span>
            {!unavailable && resolvedUnit && (
              <span className="text-xs text-muted">{resolvedUnit}</span>
            )}
          </div>
          {readiness && (
            <div className="mt-1">
              <Badge size="sm" variant={readiness.variant}>
                {readiness.label}
              </Badge>
            </div>
          )}
        </div>
        {Icon && (
          <div className="flex shrink-0 items-center justify-center w-9 h-9 rounded-lg border border-border-soft bg-surface-2 text-muted">
            <Icon className="w-4 h-4" />
          </div>
        )}
      </div>
    </Card>
  )
}

function InterventionRow({ item }) {
  return (
    <div className="flex items-center gap-3 rounded-lg border border-border-soft bg-surface-2 px-3 py-2.5">
      <div className="flex items-center justify-center w-8 h-8 rounded-lg border border-border-soft bg-surface-3 text-muted">
        <item.icon className="w-4 h-4" />
      </div>
      <div className="flex flex-col">
        <span className="text-xs font-medium text-mist">{item.label}</span>
        <span className="text-[10px] font-mono text-muted-soft">{item.value}</span>
      </div>
    </div>
  )
}

function ReadinessBadge({ state }) {
  const meta = READINESS_META[state] ?? { label: state ?? 'Unknown', variant: 'subtle' }
  return (
    <Badge size="sm" variant={meta.variant}>
      {meta.label}
    </Badge>
  )
}

function CellResultsTable({ cells, selectedCells = [], onCellSelect = null }) {
  if (!cells || cells.length === 0) {
    return (
      <EmptyState
        icon={Hexagon}
        title="No cell results"
        description="Cell-level simulation results will appear here once a run confirms them."
      />
    )
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-xs">
        <thead>
          <tr className="text-left text-[10px] uppercase tracking-wider text-muted-soft border-b border-border-soft">
            <th className="py-2 pr-3 w-6" aria-label="Selection" />
            <th className="py-2 pr-3">H3 Cell</th>
            <th className="py-2 pr-3">Readiness</th>
            <th className="py-2 pr-3">Air</th>
            <th className="py-2 pr-3">Heat</th>
            <th className="py-2 pr-3">CSI</th>
            <th className="py-2">Δ Risk</th>
          </tr>
        </thead>
        <tbody>
          {cells.map((cell) => {
            const air = cell.baseline_risk?.air_pollution_risk?.overall_score
            const heat = cell.baseline_risk?.heat_stress_risk?.overall_score
            const csi = cell.baseline_risk?.compound_stress?.csi
            const isSelected = selectedCells.includes(cell.h3_index)
            return (
              <tr
                key={cell.h3_index}
                onClick={onCellSelect ? () => onCellSelect(cell.h3_index) : undefined}
                aria-selected={isSelected}
                className={`border-b border-border-soft last:border-0 ${
                  onCellSelect ? 'cursor-pointer transition-colors' : ''
                } ${isSelected ? 'bg-emerald-500/10' : 'hover:bg-surface-2'}`}
              >
                <td className="py-2 pr-3">
                  <span
                    className={`inline-flex items-center justify-center w-3.5 h-3.5 rounded border ${
                      isSelected
                        ? 'bg-emerald-500 border-emerald-500 text-surface'
                        : 'border-border-soft'
                    }`}
                    aria-hidden="true"
                  >
                    {isSelected ? '✓' : ''}
                  </span>
                </td>
                <td className="py-2 pr-3 font-mono text-mist-soft">{cell.h3_index}</td>
                <td className="py-2 pr-3">
                  <ReadinessBadge state={cell.readiness_state} />
                </td>
                <td className="py-2 pr-3 text-mist-soft">
                  {air != null ? air.toFixed(1) : 'Not available'}
                </td>
                <td className="py-2 pr-3 text-mist-soft">
                  {heat != null ? heat.toFixed(1) : 'Not available'}
                </td>
                <td className="py-2 pr-3 text-mist-soft">
                  {csi != null ? csi.toFixed(1) : 'Not available'}
                </td>
                <td className="py-2 text-mist-soft">
                  {cell.risk_delta != null ? JSON.stringify(cell.risk_delta) : 'Not available'}
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

function CellDetailPanel({ selectedCells, cells, mapCells }) {
  if (!selectedCells || selectedCells.length === 0) {
    return (
      <EmptyState
        icon={Hexagon}
        title="No cell selected"
        description="Click a hexagon on the map or a row in the cell results table to inspect it."
      />
    )
  }

  return (
    <div className="space-y-3">
      {selectedCells.map((h3Index) => {
        const runCell = cells.find((c) => c.h3_index === h3Index) ?? null
        const mapCell = mapCells.find((c) => c.h3_index === h3Index) ?? null
        if (!runCell && !mapCell) {
          return (
            <div
              key={h3Index}
              className="rounded-lg border border-border-soft bg-surface-2 p-3 text-xs text-muted-soft"
            >
              <p className="font-mono text-mist break-all">{h3Index}</p>
              <p className="mt-1">Not available in current backend data.</p>
            </div>
          )
        }

        const baseRisk = runCell?.baseline_risk ?? null
        const airScore = baseRisk
          ? baseRisk.air_pollution_risk?.overall_score ?? null
          : mapCell?.air_pollution_risk?.overall_score ?? null
        const heatScore = baseRisk
          ? baseRisk.heat_stress_risk?.overall_score ?? null
          : mapCell?.heat_stress_risk?.overall_score ?? null
        const csiScore = baseRisk
          ? baseRisk.compound_stress?.csi ?? null
          : mapCell?.compound_stress?.csi ?? null
        const resolution = runCell?.resolution ?? mapCell?.resolution ?? null
        const readinessState = runCell?.readiness_state ?? null
        const dataClassification = runCell?.data_classification ?? null
        const missingReason = runCell?.missing_reason ?? null

        return (
          <div key={h3Index} className="rounded-lg border border-border-soft bg-surface-2 p-3 space-y-2">
            <div className="flex items-center justify-between gap-2">
              <p className="font-mono text-xs text-mist break-all">{h3Index}</p>
              <Badge size="sm" variant={runCell ? 'emerald' : 'subtle'}>
                {runCell ? 'Simulation result' : 'Map cell only'}
              </Badge>
            </div>

            <div className="grid grid-cols-2 gap-x-3 gap-y-1 text-[11px]">
              <span className="text-muted-soft">Resolution</span>
              <span className="text-mist-soft">{resolution ?? 'Not available'}</span>
              <span className="text-muted-soft">Baseline readiness</span>
              <span className="text-mist-soft">
                {readinessState ? <ReadinessBadge state={readinessState} /> : 'Not available'}
              </span>
              <span className="text-muted-soft">Data classification</span>
              <span className="text-mist-soft">
                {dataClassification ?? 'Not available'}
              </span>
              <span className="text-muted-soft">Missing reason</span>
              <span className="text-mist-soft">{missingReason ?? 'Not available'}</span>
            </div>

            <div className="grid grid-cols-3 gap-2 text-center">
              <div className="rounded-lg border border-border-soft p-2">
                <p className="text-[9px] text-muted-soft uppercase tracking-wide">Air risk</p>
                <p className="text-sm font-bold text-emerald-400">
                  {airScore != null ? airScore.toFixed(1) : 'Not available'}
                </p>
              </div>
              <div className="rounded-lg border border-border-soft p-2">
                <p className="text-[9px] text-muted-soft uppercase tracking-wide">Heat risk</p>
                <p className="text-sm font-bold text-amber-400">
                  {heatScore != null ? heatScore.toFixed(1) : 'Not available'}
                </p>
              </div>
              <div className="rounded-lg border border-border-soft p-2">
                <p className="text-[9px] text-muted-soft uppercase tracking-wide">CSI</p>
                <p className="text-sm font-bold text-violet-400">
                  {csiScore != null ? csiScore.toFixed(1) : 'Not available'}
                </p>
              </div>
            </div>
          </div>
        )
      })}
    </div>
  )
}

function AppFooterNote() {
  return (
    <div className="flex items-center gap-1.5 text-[10px] text-muted-soft italic">
      Readiness and risk values are reported verbatim from the backend. Unavailable values are
      shown as "Not available" — never zero or inferred.
    </div>
  )
}

export function DigitalTwinPage() {
  const [scenarios, setScenarios] = useState([])
  const [scenariosLoading, setScenariosLoading] = useState(true)
  const [scenariosError, setScenariosError] = useState(null)
  const [selectedScenarioId, setSelectedScenarioId] = useState(null)

  const [runs, setRuns] = useState([])
  const [runsLoading, setRunsLoading] = useState(false)
  const [runsError, setRunsError] = useState(null)

const [cells, setCells] = useState([])
const [cellsLoading, setCellsLoading] = useState(false)
const [cellsError, setCellsError] = useState(null)

const [selectedCells, setSelectedCells] = useState([])
const [mapCells, setMapCells] = useState([])

// Scenario creation state
const [scenarioCreationOpen, setScenarioCreationOpen] = useState(false)
const [scenarioCreationLoading, setScenarioCreationLoading] = useState(false)
const [scenarioCreationError, setScenarioCreationError] = useState(null)
const [scenarioCreationSuccess, setScenarioCreationSuccess] = useState(null)

// Scenario form fields
const [newScenarioName, setNewScenarioName] = useState('')
const [newScenarioDescription, setNewScenarioDescription] = useState('')
const [newScenarioCity, setNewScenarioCity] = useState('Bengaluru')
const [newScenarioResolution, setNewScenarioResolution] = useState(7)

// Interventions for new scenario
const [newInterventions, setNewInterventions] = useState([])

// Track if form has unsaved changes
const [formHasChanges, setFormHasChanges] = useState(false)

const cancelledRef = useRef(false)

  const latestRun = runs.length > 0 ? runs[0] : null

  useEffect(() => {
    let cancelled = false
    setScenariosLoading(true)
    setScenariosError(null)
    getScenarios()
      .then((data) => {
        if (cancelled) return
        const list = Array.isArray(data) ? data : []
        setScenarios(list)
        setSelectedScenarioId((prev) => prev ?? (list.length > 0 ? list[0].id : null))
      })
      .catch((error) => {
        if (!cancelled) setScenariosError(error)
      })
      .finally(() => {
        if (!cancelled) setScenariosLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    if (!selectedScenarioId) {
      setRuns([])
      setCells([])
      return
    }
    let cancelled = false
    setRunsLoading(true)
    setRunsError(null)
    getScenarioRuns(selectedScenarioId)
      .then((data) => {
        if (cancelled) return
        setRuns(Array.isArray(data?.runs) ? data.runs : [])
      })
      .catch((error) => {
        if (!cancelled) {
          setRuns([])
          setRunsError(error)
        }
      })
      .finally(() => {
        if (!cancelled) setRunsLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [selectedScenarioId])

  useEffect(() => {
    if (!latestRun?.id) {
      setCells([])
      return
    }
    let cancelled = false
    setCellsLoading(true)
    setCellsError(null)
    getRunCells(latestRun.id)
      .then((data) => {
        if (cancelled) return
        setCells(Array.isArray(data) ? data : [])
      })
      .catch((error) => {
        if (!cancelled) {
          setCells([])
          setCellsError(error)
        }
      })
      .finally(() => {
        if (!cancelled) setCellsLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [latestRun?.id])

useEffect(() => {
  let cancelled = false
  async function loadMapCells() {
    const { cells: c } = await fetchRiskCells({ limit: 200, offset: 0 })
    if (!cancelled) setMapCells(c || [])
  }
  loadMapCells()
  return () => {
    cancelled = true
  }
}, [])

useEffect(() => {
  cancelledRef.current = false
  return () => {
    cancelledRef.current = true
  }
}, [])

const representativeCell = useMemo(() => (cells.length > 0 ? cells[0] : null), [cells])

  const airScore = representativeCell?.baseline_risk?.air_pollution_risk?.overall_score
  const heatScore = representativeCell?.baseline_risk?.heat_stress_risk?.overall_score
  const csiScore = representativeCell?.baseline_risk?.compound_stress?.csi
  const readiness = representativeCell?.readiness_state ?? latestRun?.readiness_state ?? null

  const readinessMeta = READINESS_META[readiness] ?? null

  const toggleCellSelection = useCallback((h3Index) => {
    setSelectedCells((prev) => prev.includes(h3Index) ? prev.filter(c => c !== h3Index) : [...prev, h3Index])
  }, [])

  const clearSelection = useCallback(() => setSelectedCells([]), [])

  // --- Scenario creation handlers ---

  const openScenarioCreation = useCallback(() => {
    setScenarioCreationError(null)
    setScenarioCreationSuccess(null)
    setNewInterventions([])
    setScenarioCreationOpen(true)
  }, [])

  const closeScenarioCreation = useCallback(() => {
    setScenarioCreationOpen(false)
    setNewScenarioName('')
    setNewScenarioDescription('')
    setNewScenarioCity('Bengaluru')
    setNewScenarioResolution(7)
    setNewInterventions([])
    setScenarioCreationError(null)
    setScenarioCreationSuccess(null)
    setFormHasChanges(false)
  }, [])

  const addIntervention = useCallback(() => {
    setNewInterventions((prev) => [
      ...prev,
      { intervention_type: 'tree_canopy', intensity_pct: 50, parameters: null },
    ])
    setFormHasChanges(true)
  }, [])

  const removeIntervention = useCallback((index) => {
    setNewInterventions((prev) => prev.filter((_, i) => i !== index))
    setFormHasChanges(true)
  }, [])

  const changeInterventionType = useCallback((index, type) => {
    setNewInterventions((prev) =>
      prev.map((item, i) => (i === index ? { ...item, intervention_type: type } : item)),
    )
    setFormHasChanges(true)
  }, [])

  const changeInterventionIntensity = useCallback((index, value) => {
    const parsed = value === '' ? null : Number(value)
    const valid =
      parsed !== null && Number.isFinite(parsed) && parsed >= 0 && parsed <= 100
    setNewInterventions((prev) =>
      prev.map((item, i) => (i === index ? { ...item, intensity_pct: valid ? parsed : null } : item)),
    )
    setFormHasChanges(true)
  }, [])

  const validateForm = useCallback(() => {
    const errors: string[] = []
    if (!newScenarioName || !newScenarioName.trim()) {
      errors.push('Scenario name is required.')
    }
    if (selectedCells.length === 0) {
      errors.push('Select at least one H3 cell on the map or in the cell results table.')
    }
    for (const intervention of newInterventions) {
      const intensity = intervention.intensity_pct
      if (intensity === null || intensity === undefined || !Number.isFinite(intensity)) {
        errors.push(
          `Intervention "${intervention.intervention_type}" requires a valid intensity (0-100).`,
        )
      } else if (intensity < 0 || intensity > 100) {
        errors.push(
          `Intervention "${intervention.intervention_type}" intensity must be between 0 and 100.`,
        )
      }
    }
    return errors
  }, [newScenarioName, selectedCells, newInterventions])

  const handleCreateScenario = useCallback(async () => {
    const errors = validateForm()
    if (errors.length > 0) {
      setScenarioCreationError(errors.join(' '))
      return
    }

    setScenarioCreationLoading(true)
    setScenarioCreationError(null)
    setScenarioCreationSuccess(null)

    const payload = {
      name: newScenarioName.trim(),
      description: newScenarioDescription.trim() || undefined,
      city: newScenarioCity || 'Bengaluru',
      h3_resolution: newScenarioResolution,
      target_h3_cells: [...selectedCells],
      interventions: newInterventions.map((inv) => ({
        intervention_type: inv.intervention_type,
        intensity_pct: inv.intensity_pct,
        parameters: inv.parameters,
      })),
    }

    try {
      const created = await createScenario(payload)
      if (!cancelledRef.current) {
        setScenarioCreationSuccess(`Scenario "${created.name}" created successfully.`)
        setScenarioCreationOpen(false)
        // Refresh scenario list and select the newly created scenario.
        getScenarios()
          .then((data) => {
            if (!cancelledRef.current) {
              const list = Array.isArray(data) ? data : []
              setScenarios(list)
              setSelectedScenarioId(created.id)
              setRuns([])
              setCells([])
            }
          })
          .catch((error) => {
            if (!cancelledRef.current) setScenariosError(error)
          })
      }
    } catch (error) {
      if (!cancelledRef.current) {
        if (error instanceof SimulationApiError) {
          setScenarioCreationError(error.message || 'Failed to create scenario.')
        } else {
          setScenarioCreationError('Failed to create scenario.')
        }
      }
    } finally {
      if (!cancelledRef.current) {
        setScenarioCreationLoading(false)
      }
    }
  }, [
    newScenarioName,
    newScenarioDescription,
    newScenarioCity,
    newScenarioResolution,
    selectedCells,
    newInterventions,
    validateForm,
  ])

  const resetCreationForm = useCallback(() => {
    setNewScenarioName('')
    setNewScenarioDescription('')
    setNewScenarioCity('Bengaluru')
    setNewScenarioResolution(7)
    setNewInterventions([])
    setScenarioCreationError(null)
    setScenarioCreationSuccess(null)
    setFormHasChanges(false)
  }, [])

  const selectedScenario = useMemo(
    () => scenarios.find((s) => s.id === selectedScenarioId) ?? null,
    [scenarios, selectedScenarioId],
  )

  const onSelectScenario = useCallback((id) => {
    setSelectedScenarioId(id)
    setRuns([])
    setCells([])
  }, [])

  return (
    <div className="space-y-6">
      <SectionTitle
        title="Environmental Digital Twin"
        subtitle="A virtual replica of the neighbourhood for scenario exploration and intervention planning"
        action={
          <div className="flex items-center gap-2">
            <Badge variant={selectedScenario ? 'outline' : 'subtle'} size="sm">
              <Hexagon className="w-3 h-3 mr-1" />
              {selectedScenario ? selectedScenario.name : 'No scenario selected'}
            </Badge>
          </div>
        }
      />

      {/* Scenario selector bar */}
      <Card padded>
        <CardContent className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex flex-col gap-1">
            <p className="text-xs font-medium text-mist">Active scenario</p>
            <p className="text-[10px] text-muted">
              {selectedScenario
                ? `City: ${selectedScenario.city ?? '—'} · Resolution: ${selectedScenario.h3_resolution ?? '—'}`
                : 'Select a scenario to view its digital twin state.'}
            </p>
          </div>
          <div className="flex items-center gap-2">
            {scenariosLoading ? (
              <LoadingState small />
            ) : scenariosError ? (
              <Badge size="sm" variant="rose">
                Failed to load scenarios
              </Badge>
            ) : (
              <select
                value={selectedScenarioId ?? ''}
                onChange={(e) => onSelectScenario(e.target.value || null)}
                className="bg-surface-2 border border-border-soft rounded-lg px-3 py-1.5 text-xs text-mist focus:outline-none focus:ring-1 focus:ring-emerald-500"
                aria-label="Select simulation scenario"
              >
                {scenarios.length === 0 && <option value="">No scenarios</option>}
                {scenarios.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </select>
            )}
            <button
              type="button"
              disabled
              className="inline-flex items-center gap-1.5 rounded-lg border border-border-soft bg-surface-3 px-3 py-1.5 text-xs text-muted-soft cursor-not-allowed opacity-70"
              title="Scenario creation will be enabled in a later milestone"
            >
              <Plus className="w-3 h-3" />
              New scenario
            </button>
          </div>
        </CardContent>
      </Card>

      {/* KPI cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard
          title="Air pollution risk"
          score={airScore}
          icon={Droplets}
          readiness={readinessMeta ? { label: readinessMeta.label, variant: readinessMeta.variant } : null}
        />
        <KpiCard
          title="Heat stress risk"
          score={heatScore}
          icon={Thermometer}
          readiness={null}
        />
        <KpiCard
          title="Compound Stress Index"
          score={csiScore}
          icon={Gauge}
          readiness={null}
        />
        <KpiCard
          title="Baseline readiness"
          score={null}
          icon={ListChecks}
          readiness={null}
        />
      </div>

      {/* Readiness summary row */}
      <Card padded>
        <CardContent className="flex flex-col gap-2">
          <div className="flex items-center gap-2">
            <span className="text-xs font-medium text-mist">Run readiness</span>
            {latestRun ? (
              <ReadinessBadge state={latestRun.readiness_state} />
            ) : (
              <Badge size="sm" variant="subtle">
                No runs
              </Badge>
            )}
          </div>
          <p className="text-[10px] text-muted-soft">
            {latestRun
              ? `Methodology ${latestRun.methodology_version ?? '—'} · executed ${latestRun.executed_at ?? '—'}`
              : 'No simulation run has been executed for this scenario yet.'}
          </p>
        </CardContent>
      </Card>

      {/* Main map + intervention panel */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="lg:col-span-8 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-mist">Environmental risk map</h3>
            <span className="text-[10px] text-muted-soft">Live H3 risk overlay</span>
          </div>

          {/* Selection toolbar */}
          <Card padded>
            <CardContent className="flex flex-col gap-2">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-medium text-mist">
                  Selected cells
                  <Badge size="sm" variant="subtle" className="ml-2">
                    {selectedCells.length}
                  </Badge>
                </span>
                <button
                  type="button"
                  onClick={clearSelection}
                  disabled={selectedCells.length === 0}
                  className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 text-xs transition-colors ${
                    selectedCells.length > 0
                      ? 'border-border-soft bg-surface-3 text-mist-soft hover:bg-surface-2 cursor-pointer'
                      : 'border-border-soft bg-surface-3 text-muted-soft cursor-not-allowed opacity-60'
                  }`}
                  title="Clear all selected cells"
                >
                  Clear selection
                </button>
              </div>
              {selectedCells.length === 0 ? (
                <p className="text-[10px] text-muted-soft">
                  Click a hexagon on the map or a row in the cell results table to select it.
                  Click again to deselect.
                </p>
              ) : (
                <div className="flex flex-wrap gap-1">
                  {selectedCells.map((h3Index) => (
                    <button
                      key={h3Index}
                      type="button"
                      onClick={() => toggleCellSelection(h3Index)}
                      className="inline-flex items-center gap-1 rounded-full border border-emerald-subtle bg-emerald-subtle px-2 py-0.5 text-[10px] font-mono text-emerald-soft hover:border-rose-soft hover:bg-rose-soft hover:text-rose"
                      title="Deselect this cell"
                    >
                      {h3Index}
                    </button>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          <EnvironmentalMap
            center={[12.9716, 77.5946]}
            zoom={11}
            height={480}
            className="w-full"
            selectedCells={selectedCells}
            onCellSelect={toggleCellSelection}
          />
        </div>

        <div className="lg:col-span-4 space-y-3">
          <h3 className="text-sm font-semibold text-mist">Interventions</h3>
          <Card padded>
            <CardContent className="space-y-2">
              <p className="text-[10px] text-muted-soft">
                Intervention catalogue for scenario planning. Application is not yet enabled in
                this milestone.
              </p>
              <div className="space-y-2">
                {INTERVENTION_TYPES.map((item) => (
                  <InterventionRow key={item.value} item={item} />
                ))}
              </div>
            </CardContent>
          </Card>

          <h3 className="text-sm font-semibold text-mist">Cell details</h3>
          <Card padded>
            <CardContent>
            <CellDetailPanel
              selectedCells={selectedCells}
              cells={cells}
              mapCells={mapCells}
            />
            </CardContent>
          </Card>
        </div>
      </div>


      {/* Scenario area: latest run cell results */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-semibold text-mist">Latest run — cell results</h3>
          <span className="text-[10px] text-muted-soft">
            {latestRun ? `${cells.length} cell(s)` : 'No run'}
          </span>
        </div>
        <Card padded>
          <CardContent>
            {cellsLoading ? (
              <LoadingState />
            ) : cellsError ? (
              <ErrorState
                title="Could not load cell results"
                description={cellsError.message}
              />
            ) : runsLoading ? (
              <LoadingState message="Loading runs…" />
            ) : runsError ? (
              <ErrorState
                title="Could not load runs"
                description={runsError.message}
              />
            ) : !selectedScenario ? (
              <EmptyState
                icon={ListChecks}
                title="No scenario selected"
                description="Select or create a scenario to view its digital twin state."
              />
            ) : (
              <CellResultsTable cells={cells} selectedCells={selectedCells} onCellSelect={toggleCellSelection} />
            )}
          </CardContent>
        </Card>
      </div>

      <AppFooterNote />
    </div>
  )
}

export default DigitalTwinPage