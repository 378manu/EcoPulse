# EcoPulse
Environmental information is spread across many apps and often shows only city-wide numbers. People see values like AQI, temperature, and UV, but they struggle to understand what they mean together or what to do. EcoPulse brings this data into one place, maps neighbourhood risk, and gives clear, practical guidance
# EcoPulse 2.0

EcoPulse 2.0 is an environmental intelligence platform that collects location-based weather and air-quality data, aggregates observations into neighbourhood-level H3 resolution 7 hexagons in PostgreSQL/PostGIS, calculates a prototype Combined Stress Index (CSI), produces deterministic rule-based recommendations, and optionally generates a strictly validated plain-language AI explanation.

> **Disclaimer:** EcoPulse 2.0 is an informational environmental monitoring tool and prototype index. It is **not** a medical diagnosis tool and does not use personal health profiles or give medical advice.

---

## Features

1. **Location-Based Environmental Monitoring**
   - Uses browser geolocation with manual preset/coordinate fallback (`[-90, 90]`, `[-180, 180]`).
   - Fetches current weather (`temperature`, `apparent_temperature`, `relative_humidity`, `rainfall`, `wind_speed`, `uv_index`) and model-based air quality (`pm2.5`, `pm10`, `no2`, `co`, `o3`, `so2`) from Open-Meteo, normalizes payloads, and stores observations in PostgreSQL with source, timestamp, unit, and measurement type (`MEASURED`, `MODELLED`, `FORECAST`, `UNKNOWN`).
2. **Neighbourhood Environmental Risk Map (H3)**
   - Converts locations and nearby neighbourhoods into H3 resolution 7 cells (`~5.3 km` edge length).
   - Aggregates stored observations using PostGIS `Geography` + GiST spatial indexes and returns standard GeoJSON `FeatureCollection` payloads.
   - Displays selectable Air Pollution, Heat Stress, and CSI layers on Leaflet; cells without sufficient observations are explicitly styled and labelled **Insufficient data**.
3. **Combined Stress Index (CSI — Prototype)**
   - Computes `CSI = 0.5 × Air Risk + 0.5 × Heat Risk` strictly on the backend using externalized thresholds in [risk_thresholds.json](backend/app/config/risk_thresholds.json) (`csi-prototype-v1`).
   - Returns `null` if either component is missing (never guesses or replaces missing values with `0`).
4. **AI Environmental Risk Explanation**
   - Sends only structured backend data to Gemini (`GEMINI_API_KEY` env var).
   - Validates LLM output before returning it—rejects any numbers not present in the input, diagnostic phrasing, or responses missing `"This explanation is generated from EcoPulse data. It is not medical advice."`
   - Falls back gracefully with the structured data and an unavailability message if the LLM is unconfigured or unavailable.
5. **Smart Recommendation Engine**
   - Evaluates deterministic rules from [recommendation_rules.json](backend/app/config/recommendation_rules.json) into one coordinated, prioritized action list where every card identifies its `rule_id` and `threshold_triggered`.

---

## Tech Stack

- **Backend:** Python, FastAPI, SQLAlchemy, Pydantic, Alembic, Psycopg, GeoAlchemy2, H3, HTTPX
- **Database:** PostgreSQL + PostGIS (GiST spatial indexes)
- **Frontend:** React, Vite, Tailwind CSS, Leaflet, React Leaflet, Axios, Lucide React, Oxlint
- **AI:** Gemini API (`GEMINI_API_KEY`, backend-only)

---

## Database Schema (Alembic Head `9e4b1c8d2a10`)

Active tables:
- `data_source` — External data providers
- `location` — Coordinates and PostGIS `Geography(POINT, 4326)` with GiST index
- `environmental_observation` — Normalized environmental readings with timestamps and metadata
- `cell_risk_result` — H3 cell risk snapshots with PostGIS GiST index
- `csi_result` — Prototype CSI outputs with `methodology_version`
- `recommendation_log` — Optional deterministic recommendation logs

---

## API Surface (`/api/v1`)

Interactive Swagger documentation is available at `http://127.0.0.1:8000/docs`.

- `GET /api/v1/health`, `GET /api/v1/health/database` — API and PostgreSQL health checks
- `POST /api/v1/monitoring/location` — Fetch, normalize, store, and return live Open-Meteo weather + AQ, CSI, and recommendations
- `GET /api/v1/monitoring/latest` — Query latest stored observations near coordinates via PostGIS `ST_DWithin`
- `POST /api/v1/recommendations/evaluate` — Evaluate deterministic recommendation rules
- `GET /api/v1/geospatial/cells`, `GET /api/v1/geospatial/cells/geojson`, `GET /api/v1/geospatial/cells/{h3_index}` — H3 cell risk data and GeoJSON `FeatureCollection`
- `GET /api/v1/environmental-risk/air-pollution`, `/heat-stress`, `/compound-stress`, `/hotspots` — Per-cell risk metrics and hotspot detection
- `POST /api/v1/environmental-risk/explain` — Validated plain-language Gemini explanation

---

## Setup & Run

### 1. Environment Variables
Copy `backend/.env.example` to `backend/.env` and configure:
- `DATABASE_URL` (PostgreSQL + PostGIS connection string)
- `CORS_ORIGINS` (e.g. `["http://localhost:5173","http://127.0.0.1:5173"]`)
- `GEMINI_API_KEY` (optional; enables Feature 5 AI explanations)
- `GEMINI_MODEL` (optional; defaults to `gemini-2.5-flash`)

### 2. Run Migrations & Start Backend
```powershell
.\venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```
Backend runs on `http://127.0.0.1:8000` (Swagger UI at `http://127.0.0.1:8000/docs`).

### 3. Start Frontend
```powershell
npm --prefix frontend run dev
```
Frontend runs on `http://localhost:5173/`.

### 4. Run Tests, Lint & Build
```powershell
.\venv\Scripts\python.exe backend/tests/test_backend.py
.\venv\Scripts\python.exe backend/tests/test_models.py
.\venv\Scripts\python.exe backend/tests/test_phase5_h3.py
.\venv\Scripts\python.exe backend/tests/test_phase5_risk.py
.\venv\Scripts\python.exe backend/tests/test_phase5_api.py
.\venv\Scripts\python.exe backend/tests/test_monitoring_and_recommendations.py
.\venv\Scripts\python.exe backend/tests/test_geospatial_and_csi.py
.\venv\Scripts\python.exe backend/tests/test_ai_explanation.py

npm --prefix frontend run lint
npm --prefix frontend run build
```

See [METHODOLOGY.md](METHODOLOGY.md) for risk scoring formulas, thresholds, data integrity guarantees, and prototype limitations.
