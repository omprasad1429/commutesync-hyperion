# CommuteSync Architecture & Matching Methodology

## 1. System Overview
CommuteSync (**Hyperion 2026 | Problem Statement PS 3.1**) optimizes hyper-local tech park commutes across Bengaluru's **ORR (Embassy Tech Village)**, **Bellary Rd / Hebbal (Manyata Tech Park)**, **Hosur Rd (Electronic City Phase 1)**, and **CV Raman Nagar (Bagmane Tech Park)** corridors.

```
[React + Vite + Leaflet UI]  <--HTTP/JSON-->  [FastAPI REST API]
                                                     |
         +-------------------------------------------+-------------------------------------------+
         |                                           |                                           |
[Geospatial Matching Engine]               [Routing & Cache Layer]                     [Data & CO2 Impact Engine]
- EPSG:32643 UTM 43N projection            - OSRM public server                        - config.yaml single source
- 500m Shapely buffer (>=60% overlap)      - OpenRouteService fallback                 - 24 scenario rows + 300 Faker(en_IN)
- Top-5 detour check (<=10m or <=15%)      - Nominatim + Overpass (stops.json)         - SQLAlchemy + SQLite persistence
- 0-100 weighted explainable score         - Persistent routes.json cache              - No double counting (pool_id, day)
- Greedy roster-aware pool builder         - Offline corridor fallback + banner        - Park/company/person/pool CO2 + ESG CSV
- DBSCAN shuttles + First/Last mile
```

## 2. Matching Algorithm (Section 5.1)
1. **Fast Prefilter:** Same office or offices within `1.5 km`, active on the selected weekday (`Mon`–`Fri`), departure gap within rider's `flex_min`, driver `seats_available > 0`, and `women_only_pref` compatibility.
2. **Buffer Overlap:** Project driver & rider road polylines from WGS84 (`EPSG:4326`) to **UTM Zone 43N (`EPSG:32643`)**. Reject opposite-direction trips via cosine similarity; buffer driver polyline by `500 m` and require $\ge 60\%$ rider length inside buffer.
3. **Top-5 Detour Check:** Query router/cache for `driver_origin -> rider_pickup -> office` for top 5 preliminary candidates; accept if extra time $\le 10\text{ min}$ (or $\le 15\%$ of driver solo duration).
4. **Explainable Score (0–100):**
   $$\text{Score} = 100 \times \left(0.40\,\text{Overlap} + 0.20\,\text{TimeFit} + 0.20\,\text{RosterJaccard} + 0.10\,\text{DetourInv} + 0.10\,\text{Trust}\right)$$
5. **Roster-Aware Pools & DBSCAN Shuttles:** Greedy pool formation capped at `max_car_occupancy = 4` (or `2` for bikes with 1 pillion seat). Leftover unmatched riders on each day are clustered via **DBSCAN** (`eps=1.2 km, min=8` for 300 commuters; `eps=3.0 km, min=4` for the 24-person sample) into snapped shuttle hubs.
6. **First/Last Mile:** Matches homes within `3.0 km` and offices within `2.5 km` of transit stops on the same metro/bus line (`data/stops.json`), comparing e-scooter + transit time and $\text{CO}_2$ against solo car driving.

## 3. $\text{CO}_2$ Estimation & Honesty Rules (Section 5.2)
All figures are clearly labeled **"Estimated $\text{CO}_2$ avoided in our sample dataset (all data fictional)"**:
- Petrol car solo traffic: `0.15 kg/vehicle-km` (`config.yaml`)
- Shuttle / Metro: `0.03 kg/passenger-km`
- E-scooter / E-bike / Cycle: `0.02 / 0.01 / 0.0 kg/km`
- Equivalents: `21 kg CO2 / tree-year`, `2.3 kg CO2 / litre petrol`
- Accepted pools record impact once per `(pool_id, day)` in SQLite `impact_log` to prevent double counting.
