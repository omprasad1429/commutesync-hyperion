# CommuteSync — Hyper-Local Tech Park Commute & Micro-Mobility Optimizer

> **Hyperion 2026 | Problem Statement PS 3.1**  
> *All commuter profiles, companies, and coordinates are fictional/offset; all $\text{CO}_2$ numbers are estimates on sample data.*

CommuteSync is an interactive geospatial web application for Bengaluru's major tech-park corridors (**Embassy Tech Village / ORR**, **Manyata Tech Park / Bellary Rd**, **Electronic City Phase 1 / Hosur Rd**, and **Bagmane Tech Park**). It combines open routing (OSRM / OpenRouteService with cached GeoJSON fallback), UTM Zone 43N route-overlap matching, Mon–Fri hybrid roster-aware carpool & DBSCAN shuttle building, first/last-mile micro-mobility comparisons, and an honest $\text{CO}_2$ sustainability tracker.

---

## 4-Member Team Division

| Member | Role | Owned Directories | Key Deliverables |
| :--- | :--- | :--- | :--- |
| **Team 1** | **Geospatial / Backend Lead** | `app/main.py`, `app/api/`, `app/routing/`, `app/matching/` | FastAPI REST endpoints, OSRM/ORS/Nominatim client + `routes.json` cache & fallback, `EPSG:32643` 500 m buffer overlap, top-5 detour validation, 0–100 explainable matching, greedy pool builder, DBSCAN shuttles, first/last-mile comparison. |
| **Team 2** | **Frontend / Map Lead** | `web/src/store/`, `web/src/components/map/`, `web/src/components/controls/`, `web/src/components/pools/`, `web/src/App.jsx` | React 18 + Vite + Tailwind + Leaflet interactive map, OSM tiles + corridor traffic indicators, `leaflet.markercluster` offset home pins, pool-coloured route polylines, Live GPS locator, click-to-estimate route mode, Mon–Fri day slider & multi-filters. |
| **Team 3** | **Data & Impact Lead** | `config.yaml`, `data/`, `app/data_layer/`, `app/impact/`, `tests/`, `web/src/components/impact/` | Single-source `config.yaml`, 24 built-in scenario rows + seeded 300-commuter `Faker("en_IN")` generator, `stops.json`, SQLite persistence, $\text{CO}_2$ & ESG engine (no double counting), What-If simulator, leaderboard, CSV export, `pytest` suite (10 checks). |
| **Team 4** | **Product / Demo Lead** | `web/src/components/commuter/`, `web/src/components/trust/`, `web/src/components/demo/`, `docs/`, `README.md` | Commuter profile & explainability panel (`E006` match & `E024` no-match), mock Request/Accept/Decline workflow, verification badge & 250 m privacy modal, routing fallback banner, Reset Demo button, 3-minute guided demo bar & documentation. |

---

## Features Implemented (100% PDF Scope Coverage)
- **MUST:** Interactive Leaflet map (4 offices, ~250 m offset pins, pool-coloured GeoJSON polylines), cached OSRM/ORS routing with offline GeoJSON fallback, 300-commuter seeded dataset + 24 built-in scenarios, explainable matching engine (`overlap %`, `detour min`, `shared days`, `why`), Mon–Fri day slider with roster-aware pool reshuffling, and honest $\text{CO}_2$ impact tracker.
- **SHOULD:** Request / Accept / Decline pool workflow, transparent `'no match'` explanations (`E024`), mock corporate verification badge + women-only filter, DBSCAN shuttle clusters with road/stop-snapped pickup points, and First/Last-Mile Metro/Bus + E-scooter comparison.
- **STRETCH & Extras:** What-If adoption simulator (`"If 30% join"`), Company ESG Leaderboard, Employer ESG CSV export, Live GPS tracking button, peak traffic corridor overlays, and guided 3-minute demo bar.

---

## Quick Setup & Run

### 1. Backend (Python 3.10+)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
API docs available at `http://127.0.0.1:8000/docs`.

### 2. Frontend (Node.js 20+)
```powershell
cd web
npm install
npm run dev
```
Open `http://localhost:5173`.

### 3. Run Automated Verification (`pytest`)
```powershell
pytest -v
```
Verifies all 10 scenarios from Section 6.4 (including `E006` hero match, `E007` feeder rejection, `E024` no-match, Thursday roster reshuffle, bike capacity limit, double-accept $\text{CO}_2$ guard, offline routing banner, and 300-commuter matching under 5 seconds).

---

## REST API Endpoints
- `GET /commuters?day=Mon&company=&park=&women_only=&vehicle=`
- `GET /offices`
- `GET /routes/{commuter_id}`
- `POST /routes/estimate`
- `GET /match/{commuter_id}?day=Mon`
- `GET /pools?day=Mon`
- `POST /pools/{id}/request`, `/accept`, `/decline`
- `GET /impact?scope=pool|person|company|park&day=Mon`
- `GET /impact/what-if?join_pct=30&day=Mon`
- `GET /impact/export?day=Mon`
- `GET /stops`, `GET /geocode?q=`, `GET /routing/status`, `POST /demo/reset`

---

## Documentation
- [Team Ownership Structure](docs/TEAM_STRUCTURE.md)
- [Architecture & Matching Math](docs/ARCHITECTURE.md)
- [3-Minute Demo Script](docs/DEMO_SCRIPT.md)
