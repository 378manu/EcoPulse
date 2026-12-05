# EcoPulse 2.0 — Methodology & Data Integrity

## 1. Data Integrity Principles

1. **No fabricated data:** Missing or unavailable readings remain `null` (`None` in Python) and display as `"Not available"` or `"Insufficient data"`. Zero (`0.0`) is preserved only when a provider actually reports `0.0` (e.g., `0.0 mm` rainfall).
2. **Explicit provenance:** Every value carries `source`, `timestamp`, `unit`, and `measurement_type` (`MEASURED`, `MODELLED`, `FORECAST`, or `UNKNOWN`).
3. **Model-based attribution:** Open-Meteo weather (NWP model) and Open-Meteo air quality (CAMS atmospheric composition model) are tagged `MODELLED` and never presented as official ground-station sensor measurements.
4. **Backend-only risk calculation:** Air Risk, Heat Risk, and Combined Stress Index (CSI) are calculated exclusively in Python backend services; the React frontend only renders backend results.

---

## 2. Air Pollution Risk (`0–100`)

Thresholds live in [backend/app/config/risk_thresholds.json](backend/app/config/risk_thresholds.json).

- **Default standard:** CPCB NAAQS 24-hour standards (µg/m³):
  - `pm25`: `60.0` · `pm10`: `100.0` · `no2`: `80.0` · `so2`: `80.0` · `co`: `2000.0` · `o3`: `100.0`
- **Alternative standard:** WHO 2021 AQG 24-hour interim target-1 (µg/m³):
  - `pm25`: `15.0` · `pm10`: `45.0` · `no2`: `25.0` · `so2`: `40.0` · `co`: `4000.0` · `o3`: `100.0`
- **Scoring:** Per pollutant `score = min(100, (value / threshold) × 100)` (linear default; logarithmic option also supported). Overall Air Risk equals the maximum component score across available pollutants. If no valid pollutant exists, `overall_score` is `null`.

---

## 3. Heat Stress Risk (`0–100`)

Thresholds live in [backend/app/config/risk_thresholds.json](backend/app/config/risk_thresholds.json).

- **Parameters & stress thresholds:**
  - `temperature > 35.0 °C`
  - `apparent_temperature > 35.0 °C`
  - `relative_humidity > 80.0 %`
  - `wind_speed`: included as an available parameter (`stress_flag = false`)
- **Scoring:** `score = 100 × (stress-flagging parameters / available heat parameters)`.
- **Minimum requirement:** At least `3` valid heat parameters are required; otherwise `overall_score` is `null`.

---

## 4. Combined Stress Index — Prototype (`csi-prototype-v1`)

- **Formula:** `CSI = 0.5 × Air Risk + 0.5 × Heat Risk`
- **Null handling:** If either Air Risk or Heat Risk is `null`, `CSI` is `null` (`valid = false`).
- **Categories:** `0–20` Low · `>20–40` Moderate · `>40–60` Elevated · `>60–80` High · `>80–100` Very High.
- **Label:** `"Prototype index. Not a validated or medical score."`

---

## 5. H3 Spatial Aggregation

- Uses H3 **resolution 7** hexagons (`~5.3 km` edge length, `~12 km²` area) via `h3` Python.
- Nearby neighbourhood queries use PostGIS `ST_DWithin` over `location.geom` (GiST-indexed `Geography(POINT, 4326)`).
- Each cell carries `readiness_status` (`sufficient`, `partial`, `insufficient_data`), `sources`, and `missing_reasons`. Unmonitored neighbouring cells are returned as `insufficient_data` and styled gray—never green/safe.

---

## 6. Deterministic Recommendation Engine (`rec-rules-v1`)

Thresholds and action templates live in [backend/app/config/recommendation_rules.json](backend/app/config/recommendation_rules.json). Rules are deterministic (`if/else` over configured thresholds—no AI decision-making) and produce a single coordinated, priority-ordered list (`high` → `moderate` → `low` → `info`) with rule attribution (`rule_id`, `threshold_triggered`).

---

## 7. AI Explanation Layer & Validation

- Sends only structured backend JSON to Gemini (`gemini-2.5-flash` by default).
- Rejects any response that:
  1. Fails to end with `"This explanation is generated from EcoPulse data. It is not medical advice."`
  2. Contains diagnostic or predictive medical phrasing.
  3. Contains any number not present in the structured input (excluding chemical identifiers like `PM2.5`, `NO2`, `H3` and exact input timestamp/version strings).

---

## 8. Unvalidated Aspects & Limitations

- **Uncalibrated CSI:** Equal `0.5 / 0.5` weights and prototype heat-flag proportions are heuristic and not empirically or clinically calibrated.
- **Modelled AQ data:** CAMS global/regional models smooth hyper-local street-level pollution spikes compared to physical reference monitors.
- **AI output:** Depends on `GEMINI_API_KEY` availability and remains an explanatory layer only.
