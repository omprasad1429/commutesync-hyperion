# CommuteSync 3-Minute Demo Script (Section 6.6 & 4.4)

## Setup Before Pitch
1. Ensure backend (`uvicorn app.main:app --port 8000`) and frontend (`npm run dev` on port `5173`) are running.
2. Confirm the app starts in **300 Commuters** mode on **Monday** (all routes served cleanly from committed `data/routes.json`).

## Walkthrough (3 Minutes)
- **0:00 — Problem (20 s):** Peak-hour ORR, Bellary Rd, and Hosur Rd traffic has single-occupancy cars and mismatched hybrid office rosters.
- **0:20 — Map (30 s):** Show **300 fake commuters** (~250 m privacy offset pins) across **ETV, MNY, ECP1, BGM**. Select **Monday** and filter by company (`Nimbus Labs`) or Women-Only.
- **0:50 — Match (60 s):** Click **E006 Hero Match** (`Sneha Kulkarni`, Bellandur → ETV). Show high route overlap with **E001** (`Aarav Nair`), low detour, 3 shared days (`Mon–Wed`), explainable `why` badge, and First/Last-Mile comparison. Click **Request** and **Accept Pool** to record impact once.
- **1:50 — Hybrid Roster & No-Match (30 s):** Switch the day slider to **Thursday** — watch pools reshuffle as `11100` commuters stay home. Click **E024** (`06:45` departure) to show the transparent **`no match`** explanation and suggested time window.
- **2:20 — Impact & Wow Factor (30 s):** Open **$\text{CO}_2$ Impact** tab: animated counters (kg saved, cars removed, trees, petrol litres), baseline vs pooled chart, company ESG leaderboard, **What-If Simulator** (`if 30% join`), and **Employer ESG CSV** export.
- **2:50 — Close (10 s):** Scales across all Bengaluru tech corridors with `config.yaml`-driven thresholds and employer ESG reporting.
