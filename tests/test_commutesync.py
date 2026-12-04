"""Team 3 (Data & Impact Lead): Automated verification suite covering Section 6.4 Test Checklist."""

from __future__ import annotations

import time

import pytest
from fastapi.testclient import TestClient

from app.data_layer.database import SessionLocal, init_db, seed_database
from app.main import app


@pytest.fixture(scope="module")
def client():
    init_db()
    db = SessionLocal()
    try:
        seed_database(db, dataset="sample24")
    finally:
        db.close()
    with TestClient(app) as c:
        yield c


def test_01_same_route_same_day_close_time_high_score(client: TestClient):
    """Test 1: Same route, same day, close time -> E006 matches E001 with high score."""
    client.post("/demo/reset?dataset=sample24")
    resp = client.get("/match/E006?day=Mon")
    assert resp.status_code == 200
    data = resp.json()
    matches = data["matches"]
    assert len(matches) >= 1
    drivers = [m["driver"] for m in matches]
    assert "E001" in drivers
    e001 = next(m for m in matches if m["driver"] == "E001")
    assert e001["score"] >= 70.0
    assert e001["overlap_pct"] >= 60
    assert "Route overlap" in e001["why"]


def test_02_opposite_direction_or_different_feeder_rejected_or_low(client: TestClient):
    """Test 2 & 6: Opposite/different feeder (Whitefield E007 vs Bellandur E006) rejected or low."""
    client.post("/demo/reset?dataset=sample24")
    # Wednesday: both E006 (Bellandur) and E007 (Whitefield) are in office, E007 leaves 08:00 vs 08:20
    resp = client.get("/match/E006?day=Wed")
    assert resp.status_code == 200
    drivers = [m["driver"] for m in resp.json()["matches"]]
    assert "E007" not in drivers


def test_03_different_office_day_filtered_out(client: TestClient):
    """Test 3: Different office day -> E006 (11100) absent on Thu is filtered out."""
    client.post("/demo/reset?dataset=sample24")
    resp = client.get("/match/E006?day=Thu")
    assert resp.status_code == 200
    data = resp.json()
    assert data["matches"] == []
    assert "not scheduled in office" in data["no_match_reason"]


def test_04_departure_gap_beyond_flexibility_e024(client: TestClient):
    """Test 4: Departure gap beyond flexibility (E024 at 06:45) -> filtered; no-match message + suggestion."""
    client.post("/demo/reset?dataset=sample24")
    resp = client.get("/match/E024?day=Mon")
    assert resp.status_code == 200
    data = resp.json()
    assert data["matches"] == []
    assert data["no_match_reason"] is not None
    assert "later time" in (data["suggestion"] or "").lower()


def test_05_driver_no_free_seat_not_recommended(client: TestClient):
    """Test 5: Commuters with 0 seats (e.g. E002, E008) are never recommended as drivers."""
    client.post("/demo/reset?dataset=sample24")
    resp = client.get("/match/E006?day=Mon")
    assert resp.status_code == 200
    for m in resp.json()["matches"]:
        assert m["seats_left"] > 0
        assert m["driver"] not in {"E002", "E008"}


def test_06_bike_seat_capacity_filtering(client: TestClient):
    """Bike drivers (E004, E023) have 1 pillion seat and never exceed 2 total riders."""
    client.post("/demo/reset?dataset=sample24")
    resp = client.get("/pools?day=Tue")
    assert resp.status_code == 200
    for pool in resp.json()["pools"]:
        if pool["mode"] == "bike":
            assert len(pool["member_ids"]) <= 2
        elif pool["mode"] == "car":
            assert len(pool["member_ids"]) <= 4


def test_07_pool_on_day_member_absent_dissolves_on_thursday(client: TestClient):
    """Test 7: Hero pool E001+E006+E002+E008 exists on Mon, absent on Thu."""
    client.post("/demo/reset?dataset=sample24")
    mon_pools = client.get("/pools?day=Mon").json()["pools"]
    thu_pools = client.get("/pools?day=Thu").json()["pools"]
    assert any(p.get("driver_id") == "E001" for p in mon_pools)
    assert not any(p.get("driver_id") == "E001" for p in thu_pools)


def test_08_accept_same_pool_twice_records_impact_once(client: TestClient):
    """Test 8: Accepting the same pool twice records CO2 impact exactly once."""
    client.post("/demo/reset?dataset=sample24")
    pools = client.get("/pools?day=Mon").json()["pools"]
    car_pool = next(p for p in pools if p["mode"] == "car")
    pid = car_pool["id"]

    r1 = client.post(f"/pools/{pid}/accept", json={"day": "Mon"})
    assert r1.status_code == 200
    assert r1.json()["newly_recorded"] is True

    r2 = client.post(f"/pools/{pid}/accept", json={"day": "Mon"})
    assert r2.status_code == 200
    assert r2.json()["newly_recorded"] is False

    impact = client.get("/impact?scope=park&day=Mon").json()
    assert impact["accepted_only"]["pools_accepted"] == 1


def test_09_routing_api_down_uses_cached_fallback_and_banner_flag(client: TestClient):
    """Test 9: Routing API down -> cached corridor fallback used & degraded banner flag returned."""
    resp = client.post(
        "/routes/estimate",
        json={
            "start_lat": 12.9261,
            "start_lon": 77.6765,
            "end_lat": 12.9358,
            "end_lon": 77.6950,
            "force_offline": True,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["source"] == "cache_fallback"
    assert data["routing_status"]["degraded"] is True


def test_10_300_commuters_match_computation_under_5_seconds(client: TestClient):
    """Test 10: 300 commuters -> pools & match computation completes under 5 seconds."""
    t0 = time.perf_counter()
    r_reset = client.post("/demo/reset?dataset=300")
    assert r_reset.status_code == 200
    assert r_reset.json()["commuters_seeded"] == 300

    r_pools = client.get("/pools?day=Mon")
    assert r_pools.status_code == 200
    r_match = client.get("/match/E006?day=Mon")
    assert r_match.status_code == 200
    elapsed = time.perf_counter() - t0
    assert elapsed < 5.0, f"300-commuter computation took {elapsed:.2f}s (target < 5.0s)"
