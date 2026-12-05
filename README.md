# EcoPulse

A full-stack AI-Powered Environmental Health Intelligence platform.

## Overview

EcoPulse integrates environmental monitoring data (air quality, meteorology, geographic context) with spatial risk analysis using H3 hexagonal hierarchical spatial indexing. The system provides air pollution risk assessment, heat stress risk evaluation, and a prototype Compound Stress Index (CSI) that combines both components.

### Architecture

- **Backend**: FastAPI factory (`create_app()`), SQLAlchemy 2.1.9 + PostGIS 3.7, Alembic migrations
- **Frontend**: React 19 + Vite + Tailwind v4, React Leaflet for map display, Axios for API calls
- **Spatial indexing**: H3 (Uber's Hierarchical Hexagonal Spatial Index, v4.5.1) with configurable resolution 7
- **Risk methodology**: Documented prototype index using CPCB NAAQS thresholds and a documented heat-stress proxy method

### Geographic Configuration

EcoPulse uses **India, Karnataka, and Bengaluru** as its primary geographic focus:

- **India**: Initial country-level view (lat: 20.59, lng: 78.96, zoom: 5)
- **Karnataka**: State-level view (lat: 15.32, lng: 75.71, zoom: 7)
- **Bengaluru**: Primary pilot region (lat: 12.97, lng: 77.59, zoom: 11)
- **Neighbourhoods**: 12 Bengaluru areas with approximate coordinates:
  - Indiranagar (12.9716, 77.5946)
  - Koramangala (12.9334, 77.6204)
  - Whitefield (12.9693, 77.7615)
  - Jayanagar (12.9342, 77.6580)
  - Electronic City (12.9140, 77.6939)
  - Hebbal (13.0293, 77.6042)
  - Yelahanka (13.1250, 77.7183)
  - Malleshwaram (13.0368, 77.6383)
  - Rajajinagar (12.9738, 77.5802)
  - Marathahalli (12.9599, 77.7107)
  - Vijayanagar (12.9506, 77.5521)
  - HSR Layout (12.9563, 77.6940)

The map defaults to Bengaluru, Karnataka, India with OSM tiles and proper attribution.

### Completed Phases

| Phase | Status | Description |
|-------|--------|-------------|
| 1-4 | ✅ Complete | React 19/Vite frontend, FastAPI backend with `/api/v1` routes, ingestion services (Open-Meteo, OpenAQ/overpass), 42 backend tests passing |
| 5 | ✅ Complete | H3 geospatial mapping + environmental risk intelligence with service modules, API endpoints, frontend Leaflet integration, tests |
| **Geographic** | ✅ Complete | India → Karnataka → Bengaluru → Neighbourhood navigation with 12 Bengaluru neighbourhoods, location-aware dashboards, honest demo labeling |

### New in Phase 5

#### Service modules created:

- `backend/app/services/geospatial/h3_service.py` — H3 hexagonal cell operations (latlng→cell, cell→polygon/lnglat, neighbours, resolution metadata, GeoJSON output, resolution metadata).
- `backend/app/services/aggregation.py` — Groups observations into H3 cells: mean/min/max/median/count, data freshness, provenance tracking, observation counts.
- `backend/app/services/risk/pollution_risk.py` — Air Pollution Risk (CPCB NAAQS 24-hour standards: PM2.5/PM10/NO2/SO2/CO/O3, linear/log scoring, missing data handling).
- `backend/app/services/risk/heat_stress.py` — Heat Stress Risk (documented proxy method: thresholds temperature>35°C, apparent_temperature>35°C, relative_humidity>80%; score 0-100 based on proportion of stress-flagging params, requires 3+ valid params).
- `backend/app/services/risk/compound_stress.py` — Compound Stress Index: CSI = 0.5 × Air Pollution Risk + 0.5 × Heat Stress Risk. Valid only when BOTH components are valid; missing data never replaced with zero. Categories: 0-20 Low, 20-40 Moderate, 40-60 Elevated, 60-80 High, 80-100 Very High.
- `backend/app/services/risk/hotspot_detection.py` — Hotspot detection per cell: pollution hotspot (air risk ≥ threshold), heat hotspot (heat risk ≥ threshold), CSI hotspot (CSI ≥ threshold). Requires minimum observation counts and data freshness (< 48 hours). Cells with insufficient/stale data excluded with reason. Comparison to historical patterns requires supplied baseline; without one results labelled "current".
- `backend/app/services/geospatial/cell_service.py` — Orchestrates aggregation + risk computation per H3 cell.

#### API endpoints (registered under `/api/v1`):

| Endpoint | Description |
|---|---|
| `GET /api/v1/geospatial/cells` | List H3 cells with risk data (paginated, filterable by resolution, hours_back). Returns GeoJSON polygons with per-parameter aggregates and risk results. |
| `GET /api/v1/geospatial/cells/{h3_index}` | Detail for one H3 cell: centre, polygon GeoJSON, parameters, risk results. |
| `GET /api/v1/environmental-risk/air-pollution` | Per-cell air pollution risk scores (0-100). |
| `GET /api/v1/environmental-risk/heat-stress` | Per-cell heat stress risk scores (0-100). |
| `GET /api/v1/environmental-risk/compound-stress` | Per-cell CSI scores (0-100), available only when both components valid. |
| `GET /api/v1/environmental-risk/hotspots` | Detect environmental hotspots across cells with data-quality gates. |

#### Database changes

- Traceability columns `original_unit` (nullable String) and `retrieval_ts` (DateTime, server_default now()) added to `environmental_observation` via Alembic migration `b7f2c9a1d4e8`.
- No other schema changes.

#### API endpoint status

| Endpoint | Status |
|---|---|
| `GET /api/v1/geospatial/cells` | ✅ Working |
| `GET /api/v1/geospatial/cells/{h3_index}` | ✅ Working |
| `GET /api/v1/environmental-risk/air-pollution` | ✅ Working |
| `GET /api/v1/environmental-risk/heat-stress` | ✅ Working |
| `GET /api/v1/environmental-risk/compound-stress` | ✅ Working |
| `GET /api/v1/environmental-risk/hotspots` | ✅ Working |

#### Test results

- Phase 1-4 backend (`test_backend.py`): 15 tests ✅
- Phase 1-4 models (`test_models.py`): 13 tests ✅ (verifies Alembic head `b7f2c9a1d4e8` when DB is reachable)
- Phase 1-4 phase4 (`test_phase4.py`): 14 tests total (10 non-mutating unit/GET/validation tests verified ✅ during read-only regression; 4 POST observation/ingestion tests skipped during read-only regression to avoid DB writes)
- Phase 5 H3 (`test_phase5_h3.py`): 26 tests ✅
- Phase 5 risk (`test_phase5_risk.py`, synthetic): 40 tests ✅ (includes CSI category boundary checks for 20, 40, 60, 80, 100)
- Phase 5 API (`test_phase5_api.py`): 20 tests ✅
- Frontend (`oxlint` + `vite build`): 0 warnings/errors, production build succeeds ✅

#### Bengaluru data availability & known limitations

- **Bengaluru data availability**: Verified database contents (`15,129` observations) currently belong to Paris (`48.8, 2.3`, `48.8566, 2.3522`) and New York (`40.7128, -74.006`) Open-Meteo weather metrics only. There are **0 Bengaluru observations** and **0 air-quality pollutant observations** in the database; Bengaluru risk endpoints/overlays will report no data until Bengaluru observations are ingested.
- **Air pollution risk**: Requires `OPENAQ_API_KEY` env var; without it, air pollution data is unavailable and air risk/CSI return None.
- **Heat stress method**: Prototype proxy (not Heat Index or WBGT); documented thresholds only.
- **CSI is a prototype index**, NOT an official government or medical score (`0–20` Low, `>20–40` Moderate, `>40–60` Elevated, `>60–80` High, `>80–100` Very High).
- **Missing data is always labelled explicitly** — never filled with zero.
- **GeoJSON polygons**: Come from live H3 computation; demo data only used when backend API is unreachable.
- **H3 resolution 7** (~5.3 km hexagon edge): Suitable for city-scale environmental monitoring; higher resolutions produce smaller cells with fewer observations.
- **Neighbourhood coordinates**: Approximate; derived from general OSM knowledge. Not official administrative boundaries.

#### Remaining issues

- Air pollution risk data currently unavailable without OpenAQ API key configuration.
- No Bengaluru live observations yet — requires Open-Meteo (and OpenAQ when keyed) ingestion with Bengaluru coordinates.
- Some synthetic test assumptions may not match real DB data patterns exactly.
- Minor pre-existing UI layout overlap in `EnvironmentalMap.jsx`: `<Legend>` sits inside the top-left control wrapper instead of the bottom-left map corner.
- Documentation should be expanded with references to CPCB NAAQS and WHO 2021 AQG.

## Development

### Requirements

- Python 3.14, Node.js 20+, PostgreSQL 19+ with PostGIS 3.7+
- See `backend/requirements.txt` and `frontend/package.json` for full dependency lists

### Running

```powershell
# Backend
.\venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if (-not (Test-Path backend\.env)) { Copy-Item backend\.env.example backend\.env }
.\venv\Scripts\python.exe -m uvicorn backend.main:app --reload

# Frontend
npm --prefix frontend install
if (-not (Test-Path frontend\.env)) { Copy-Item frontend\.env.example frontend\.env }
npm --prefix frontend run dev
```

### Commands

- `npm --prefix frontend run lint` — oxlint, passes cleanly
- `npm --prefix frontend run build` — vite build, produces dist/ (1.5s)
- `python backend/tests/test_backend.py` — 15 Phase 1-4 tests
- `python backend/tests/test_models.py` — 13 Phase 1-4 model tests
- `python backend/tests/test_phase4.py` — 14 Phase 1-4 tests
- `python backend/tests/test_phase5_h3.py` — 26 Phase 5 H3 tests
- `python backend/tests/test_phase5_risk.py` — 34 Phase 5 risk tests
- `python backend/tests/test_phase5_api.py` — 20 Phase 5 API tests

## License

Proprietary — internal use only.