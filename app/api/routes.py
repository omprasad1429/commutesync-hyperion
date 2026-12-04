"""REST API endpoints for CommuteSync (Section 6.1)."""

from __future__ import annotations

import json
import threading
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.data_layer.database import (
    CommuterModel,
    OfficeModel,
    PoolModel,
    RosterModel,
    get_db,
    seed_database,
)
from app.data_layer.seed_data import load_stops
from app.impact.calculator import (
    aggregate_impact,
    compute_what_if,
    export_esg_csv,
    record_accepted_pool_impact,
)
from app.matching.engine import (
    DAY_NAMES,
    build_pools_for_day,
    compute_first_last_mile,
    find_matches_for_rider,
    preload_commuter_routes,
)
from app.routing.router_client import (
    geocode_place,
    get_cached_commuter_route,
    get_route,
    get_routing_status,
)

router = APIRouter()

# In-memory state tracking current active dataset ("300" or "sample24")
_ACTIVE_DATASET = {"mode": "300"}
_POOL_BUILD_LOCK = threading.Lock()


class RouteEstimateRequest(BaseModel):
    start_lat: float
    start_lon: float
    end_lat: float
    end_lon: float
    force_offline: bool = False


class PoolActionRequest(BaseModel):
    day: str = "Mon"
    commuter_id: str | None = None


def _serialize_commuter(c: CommuterModel, r: RosterModel) -> dict[str, Any]:
    roster_str = f"{r.mon}{r.tue}{r.wed}{r.thu}{r.fri}"
    return {
        "id": c.id,
        "name": c.name,
        "company": c.company,
        "work_email": c.work_email,
        "home_area": c.home_area,
        "home_lat": c.home_lat,
        "home_lon": c.home_lon,
        "office_id": c.office_id,
        "vehicle_type": c.vehicle_type,
        "seats_available": c.seats_available,
        "depart_time": c.depart_time,
        "flex_min": c.flex_min,
        "women_only_pref": bool(c.women_only_pref),
        "gender": c.gender,
        "rating": c.rating,
        "verified": bool(c.verified),
        "roster": roster_str,
        "roster_days": [DAY_NAMES[i] for i, ch in enumerate(roster_str) if ch == "1"],
    }


def _load_domain_context(db: Session) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    offices = [
        {
            "id": o.id,
            "name": o.name,
            "tech_park": o.tech_park,
            "corridor": o.corridor,
            "lat": o.lat,
            "lon": o.lon,
        }
        for o in db.query(OfficeModel).all()
    ]
    offices_map = {o["id"]: o for o in offices}

    rows = (
        db.query(CommuterModel, RosterModel)
        .join(RosterModel, CommuterModel.id == RosterModel.commuter_id)
        .order_by(CommuterModel.id)
        .all()
    )
    commuters = [_serialize_commuter(c, r) for c, r in rows]
    routes_map = preload_commuter_routes(commuters, offices_map, allow_live=False)
    return commuters, offices_map, routes_map


def _ensure_pools_for_day(
    db: Session,
    day: str,
    commuters: list[dict[str, Any]],
    offices_map: dict[str, dict[str, Any]],
    routes_map: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    with _POOL_BUILD_LOCK:
        existing = db.query(PoolModel).filter(PoolModel.day == day).all()
        if existing:
            comm_map = {c["id"]: c for c in commuters}
            result = []
            for p in existing:
                mids = json.loads(p.member_ids)
                drv = comm_map.get(p.driver_id) if p.driver_id else None
                oid = drv["office_id"] if drv else (comm_map[mids[0]]["office_id"] if mids and mids[0] in comm_map else "ETV")
                result.append(
                    {
                        "id": p.id,
                        "day": p.day,
                        "mode": p.mode,
                        "office_id": oid,
                        "driver_id": p.driver_id,
                        "driver_name": drv["name"] if drv else f"Tech Park Shuttle ({oid})",
                        "member_ids": mids,
                        "member_names": [comm_map[m]["name"] for m in mids if m in comm_map],
                        "pickup_order": json.loads(p.pickup_order),
                        "total_km": p.total_km,
                        "detour_min": p.detour_min,
                        "score": p.score,
                        "shared_days": p.shared_days,
                        "core_days": json.loads(p.core_days),
                        "stability": f"{p.shared_days} core day(s)" if p.shared_days else f"Valid on {day}",
                        "route_geojson": json.loads(p.route_geojson) if p.route_geojson else None,
                        "status": p.status,
                        "seats_left": max(0, (4 - len(mids)) if p.mode == "car" else (12 - len(mids) if p.mode == "shuttle" else 0)),
                    }
                )
            return result

        computed = build_pools_for_day(commuters, offices_map, routes_map, day=day)
        for p in computed:
            db.add(
                PoolModel(
                    id=p["id"],
                    day=day,
                    mode=p["mode"],
                    driver_id=p.get("driver_id"),
                    member_ids=json.dumps(p["member_ids"]),
                    pickup_order=json.dumps(p["pickup_order"]),
                    total_km=p["total_km"],
                    detour_min=p["detour_min"],
                    score=p["score"],
                    status=p.get("status", "suggested"),
                    shared_days=p.get("shared_days", 1),
                    core_days=json.dumps(p.get("core_days", [day])),
                    route_geojson=json.dumps(p.get("route_geojson")),
                )
            )
        db.commit()
        return computed


@router.get("/commuters")
def list_commuters(
    day: str = Query("Mon", pattern="^(Mon|Tue|Wed|Thu|Fri)$"),
    company: str = Query("", description="Filter by company name"),
    park: str = Query("", description="Filter by office_id (ETV, MNY, ECP1, BGM)"),
    women_only: bool = Query(False, description="Filter women-only preference"),
    vehicle: str = Query("", description="Filter by vehicle_type (car, bike, none)"),
    only_present: bool = Query(False, description="Return only commuters in office on day"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    commuters, offices_map, routes_map = _load_domain_context(db)
    filtered = []
    for c in commuters:
        in_office = day in c["roster_days"]
        if only_present and not in_office:
            continue
        if company and c["company"].lower() != company.lower():
            continue
        if park and c["office_id"].lower() != park.lower():
            continue
        if women_only and not c["women_only_pref"]:
            continue
        if vehicle and c["vehicle_type"].lower() != vehicle.lower():
            continue
        route = routes_map[c["id"]]
        filtered.append(
            {
                **c,
                "in_office_today": in_office,
                "distance_km": route["distance_km"],
                "duration_min": route["duration_min"],
            }
        )

    return {
        "day": day,
        "dataset": _ACTIVE_DATASET["mode"],
        "total": len(filtered),
        "commuters": filtered,
        "routing_status": get_routing_status(),
    }


@router.get("/offices")
def list_offices(db: Session = Depends(get_db)) -> dict[str, Any]:
    offices = [
        {
            "id": o.id,
            "name": o.name,
            "tech_park": o.tech_park,
            "corridor": o.corridor,
            "lat": o.lat,
            "lon": o.lon,
            "peak_traffic": {
                "ETV": {"congestion": "Severe", "avg_speed_kmh": 14, "delay_min": 28},
                "MNY": {"congestion": "High", "avg_speed_kmh": 18, "delay_min": 21},
                "ECP1": {"congestion": "High", "avg_speed_kmh": 19, "delay_min": 19},
                "BGM": {"congestion": "Moderate", "avg_speed_kmh": 22, "delay_min": 14},
            }.get(o.id, {"congestion": "Moderate", "avg_speed_kmh": 20, "delay_min": 15}),
        }
        for o in db.query(OfficeModel).all()
    ]
    return {"offices": offices}


@router.get("/routes/{commuter_id}")
def get_commuter_route(commuter_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    comm = db.query(CommuterModel).filter(CommuterModel.id == commuter_id).first()
    if not comm:
        raise HTTPException(status_code=404, detail=f"Commuter {commuter_id} not found")
    office = db.query(OfficeModel).filter(OfficeModel.id == comm.office_id).first()
    route = get_cached_commuter_route(
        comm.id, (comm.home_lat, comm.home_lon), (office.lat, office.lon), allow_live=False
    )
    return {
        "commuter_id": comm.id,
        "office_id": comm.office_id,
        **route,
        "routing_status": get_routing_status(),
    }


@router.post("/routes/estimate")
def estimate_route(payload: RouteEstimateRequest) -> dict[str, Any]:
    route = get_route(
        [(payload.start_lat, payload.start_lon), (payload.end_lat, payload.end_lon)],
        allow_live=not payload.force_offline,
        force_offline=payload.force_offline,
    )
    return {
        **route,
        "routing_status": get_routing_status(),
    }


@router.get("/match/{commuter_id}")
def match_commuter(
    commuter_id: str,
    day: str = Query("Mon", pattern="^(Mon|Tue|Wed|Thu|Fri)$"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    commuters, offices_map, routes_map = _load_domain_context(db)
    rider = next((c for c in commuters if c["id"] == commuter_id), None)
    if not rider:
        raise HTTPException(status_code=404, detail=f"Commuter {commuter_id} not found")

    match_res = find_matches_for_rider(rider, commuters, offices_map, routes_map, day=day, allow_live_detour=False)
    flm = compute_first_last_mile(rider, offices_map[rider["office_id"]], routes_map[rider["id"]])

    # Also return the pool this commuter belongs to on `day`, if any
    pools = _ensure_pools_for_day(db, day, commuters, offices_map, routes_map)
    assigned_pool = next((p for p in pools if commuter_id in p["member_ids"]), None)

    return {
        "rider": rider["id"],
        "rider_profile": rider,
        "day": day,
        "matches": match_res["matches"],
        "no_match_reason": match_res["no_match_reason"],
        "suggestion": match_res["suggestion"],
        "assigned_pool": assigned_pool,
        "first_last_mile": flm,
        "routing_status": get_routing_status(),
    }


@router.get("/pools")
def get_pools(
    day: str = Query("Mon", pattern="^(Mon|Tue|Wed|Thu|Fri)$"),
    mode: str = Query("", description="car | bike | shuttle"),
    park: str = Query("", description="office_id filter"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    commuters, offices_map, routes_map = _load_domain_context(db)
    pools = _ensure_pools_for_day(db, day, commuters, offices_map, routes_map)
    if mode:
        pools = [p for p in pools if p["mode"] == mode]
    if park:
        pools = [p for p in pools if p.get("office_id") == park]
    return {
        "day": day,
        "dataset": _ACTIVE_DATASET["mode"],
        "total": len(pools),
        "pools": pools,
        "routing_status": get_routing_status(),
    }


@router.post("/pools/{pool_id}/request")
def request_pool(pool_id: str, payload: PoolActionRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    pool = db.query(PoolModel).filter(PoolModel.id == pool_id, PoolModel.day == payload.day).first()
    if not pool:
        raise HTTPException(status_code=404, detail=f"Pool {pool_id} on {payload.day} not found")
    if pool.status != "accepted":
        pool.status = "requested"
        db.commit()
    return {"pool_id": pool.id, "day": pool.day, "status": pool.status, "message": "Carpool request sent to driver."}


@router.post("/pools/{pool_id}/accept")
def accept_pool(pool_id: str, payload: PoolActionRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    pool = db.query(PoolModel).filter(PoolModel.id == pool_id, PoolModel.day == payload.day).first()
    if not pool:
        raise HTTPException(status_code=404, detail=f"Pool {pool_id} on {payload.day} not found")

    commuters, offices_map, routes_map = _load_domain_context(db)
    solo_km = {cid: float(r["distance_km"]) for cid, r in routes_map.items()}

    pool.status = "accepted"
    db.commit()
    entry, created = record_accepted_pool_impact(db, pool, solo_km)

    return {
        "pool_id": pool.id,
        "day": pool.day,
        "status": pool.status,
        "newly_recorded": created,
        "impact_recorded": {
            "baseline_kg": entry.baseline_kg,
            "pooled_kg": entry.pooled_kg,
            "saved_kg": entry.saved_kg,
            "cars_removed": entry.cars_removed,
        },
        "message": (
            f"Pool {pool.id} accepted! Estimated {entry.saved_kg} kg CO2 saved recorded."
            if created
            else f"Pool {pool.id} already accepted; impact counted once."
        ),
    }


@router.post("/pools/{pool_id}/decline")
def decline_pool(pool_id: str, payload: PoolActionRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    pool = db.query(PoolModel).filter(PoolModel.id == pool_id, PoolModel.day == payload.day).first()
    if not pool:
        raise HTTPException(status_code=404, detail=f"Pool {pool_id} on {payload.day} not found")
    pool.status = "declined"
    db.commit()
    return {"pool_id": pool.id, "day": pool.day, "status": pool.status, "message": "Pool declined."}


@router.get("/impact")
def get_impact(
    scope: str = Query("park", pattern="^(pool|person|company|park)$"),
    day: str = Query("Mon", pattern="^(Mon|Tue|Wed|Thu|Fri)$"),
    accepted_only: bool = Query(False),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    commuters, offices_map, routes_map = _load_domain_context(db)
    pools = _ensure_pools_for_day(db, day, commuters, offices_map, routes_map)
    solo_km = {cid: float(r["distance_km"]) for cid, r in routes_map.items()}
    return aggregate_impact(
        db,
        pools_for_day=pools,
        solo_distances_km=solo_km,
        scope=scope,
        day=day,
        include_potential=not accepted_only,
    )


@router.get("/impact/what-if")
def get_what_if(
    join_pct: float = Query(30.0, ge=0.0, le=100.0),
    day: str = Query("Mon", pattern="^(Mon|Tue|Wed|Thu|Fri)$"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    commuters, offices_map, routes_map = _load_domain_context(db)
    present = [c for c in commuters if day in c["roster_days"]]
    avg_km = (
        sum(float(routes_map[c["id"]]["distance_km"]) for c in present) / max(1, len(present))
        if present
        else 12.0
    )
    return compute_what_if(join_pct=join_pct, total_commuters=len(present), avg_solo_km=avg_km)


@router.get("/impact/export")
def export_impact_csv(
    day: str = Query("Mon", pattern="^(Mon|Tue|Wed|Thu|Fri)$"),
    db: Session = Depends(get_db),
) -> PlainTextResponse:
    commuters, offices_map, routes_map = _load_domain_context(db)
    pools = _ensure_pools_for_day(db, day, commuters, offices_map, routes_map)
    solo_km = {cid: float(r["distance_km"]) for cid, r in routes_map.items()}
    data = aggregate_impact(db, pools_for_day=pools, solo_distances_km=solo_km, scope="company", day=day)
    csv_text = export_esg_csv(data)
    return PlainTextResponse(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=commutesync_esg_{day}.csv"},
    )


@router.get("/stops")
def list_stops() -> dict[str, Any]:
    return {"stops": load_stops()}


@router.get("/geocode")
def search_geocode(q: str = Query("", description="Place name in Bengaluru")) -> dict[str, Any]:
    return {"results": geocode_place(q)}


@router.get("/routing/status")
def routing_status() -> dict[str, Any]:
    return get_routing_status()


@router.post("/demo/reset")
def reset_demo(
    dataset: str = Query("300", pattern="^(300|sample24)$"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _ACTIVE_DATASET["mode"] = dataset
    info = seed_database(db, dataset=dataset)
    commuters, offices_map, routes_map = _load_domain_context(db)
    mon_pools = _ensure_pools_for_day(db, "Mon", commuters, offices_map, routes_map)
    return {
        **info,
        "mon_pools_ready": len(mon_pools),
        "message": f"Demo reset with {info['commuters_seeded']} commuters ({dataset} mode).",
    }
