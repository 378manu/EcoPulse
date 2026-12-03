# EcoPulse development setup

EcoPulse keeps its FastAPI backend and React/Vite frontend separate. Full stack is operational with geospatial support.

## Requirements

- Python 3.14 and the root `venv`
- Node.js and npm
- PostgreSQL 19+ with PostGIS 3.7+ extension
- PostGIS installed for the PostgreSQL server version

## Backend

From the workspace root in PowerShell:

```powershell
.\venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if (-not (Test-Path backend\.env)) { Copy-Item backend\.env.example backend\.env }
.\venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

Keep the existing `backend\.env` if present. Set its `DATABASE_URL` locally to the intended PostgreSQL database; do not commit it. The example file is safe to copy, but its placeholder password must be replaced locally. The API listens on port 8000 by default.

### API Endpoints

- `GET /health` — checks that the API is responding `{"status": "healthy"}`
- `GET /health/database` — checks PostgreSQL connectivity; returns `200` with `{"status": "healthy", "database": "connected"}` or `503` when unavailable
- `GET /api/v1/health` — versioned health endpoint returning `{"ok": true, "data": {"status": "healthy"}, ...}`
- `GET /api/v1/health/database` — versioned database health
- `GET /` — root status endpoint
- `GET /openapi.json` — OpenAPI spec (includes `/api/v1/*` routes)
- `GET /docs` and `GET /redoc` — interactive API documentation

### CORS

Preflight `OPTIONS /api/v1/health` with `Origin: http://localhost:5173` returns `access-control-allow-origin: http://localhost:5173`.

Database health is non-blocking: the app starts even if PostgreSQL is unreachable; `/health/database` returns `503` in that case.

### Alembic

Initial migration `1a2b3c4d5e6f_initial_schema.py` is hand-crafted and already at head. It includes:

- `CREATE EXTENSION IF NOT EXISTS postgis SCHEMA public`
- All 7 tables: `data_source`, `location`, `environmental_observation`, `environmental_alert`, `community_report`, `user_profile`, `personal_exposure_profile`
- GiST indexes on geography (`geom`) columns
- All foreign keys, unique constraints, and enum types

To generate a new autogenerate revision after adding models:

```powershell
.\venv\Scripts\python.exe -m alembic -c backend\alembic.ini revision --autogenerate -m "describe schema change"
```

Review generated migrations before applying them. The existing migration is at `backend\alembic\versions\1a2b3c4d5e6f_initial_schema.py`.

### Database verification

To verify the live database PostGIS setup:

```powershell
python backend\verify_postgis.py
```

All spatial features confirmed: PostGIS 3.7, geography columns on `location` and `community_report`, GiST indexes, distance queries returning correct meter values.

### Tests

Run the full test suite from the workspace root in PowerShell:

```powershell
python backend/tests/test_backend.py    # 15 tests (HTTP, CORS, config, health, secrets)
python backend/tests/test_models.py     # 13 tests (imports, table names, metadata,
                                        # column types, PKs, FKs, migration, config)
```

All 28 tests pass. No live PostgreSQL is required for the model tests (they verify metadata in-memory).

## Frontend

```powershell
npm --prefix frontend install
if (-not (Test-Path frontend\.env)) { Copy-Item frontend\.env.example frontend\.env }
npm --prefix frontend run dev
```

The Vite development server uses port 5173. `VITE_API_URL` in `frontend\.env` selects the FastAPI base URL. The Axios client is in `frontend\src\lib\api.js`.

Useful checks:

```powershell
npm --prefix frontend run lint      # oxlint, passes cleanly
npm --prefix frontend run build      # vite build, produces dist/ (1.25s)
```

## Current machine status

PostgreSQL 19 with PostGIS 3.7 is running and reachable. All database tables, indexes, and spatial columns are verified. All 28 tests pass. Frontend lint and production build succeed. Deployment-ready.

Previously the database host in `backend\.env` did not resolve from this machine; this has been corrected to `127.0.0.1:5432`.