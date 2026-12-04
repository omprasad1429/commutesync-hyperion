"""Core geospatial matching engine for CommuteSync (Section 5.1)."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
from pyproj import Transformer
from shapely.geometry import LineString
from sklearn.cluster import DBSCAN

from app.data_layer.config_loader import get_config
from app.data_layer.seed_data import load_stops
from app.routing.router_client import get_cached_commuter_route, get_route, haversine_km

DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri"]
_TO_UTM43N = Transformer.from_crs("EPSG:4326", "EPSG:32643", always_xy=True)
_PROJ_LINE_CACHE: dict[tuple[Any, ...], LineString] = {}
_PROJ_BUF_CACHE: dict[tuple[Any, ...], Any] = {}


def _to_minutes(hhmm: str) -> int:
    hh, mm = hhmm.split(":")
    return int(hh) * 60 + int(mm)


def _roster_days(roster_str: str) -> set[str]:
    return {DAY_NAMES[i] for i, ch in enumerate(roster_str[:5]) if ch == "1"}


def _geom_key(geojson: dict[str, Any]) -> tuple[Any, ...]:
    coords = geojson.get("coordinates") or []
    if not coords:
        return (0,)
    return (len(coords), coords[0][0], coords[0][1], coords[-1][0], coords[-1][1])


def _project_line(geojson: dict[str, Any]) -> LineString:
    key = _geom_key(geojson)
    cached = _PROJ_LINE_CACHE.get(key)
    if cached is not None:
        return cached
    coords = geojson.get("coordinates") or []
    if len(coords) < 2:
        line = LineString([(0.0, 0.0), (1.0, 1.0)])
    else:
        lons = [float(c[0]) for c in coords]
        lats = [float(c[1]) for c in coords]
        xs, ys = _TO_UTM43N.transform(lons, lats)
        line = LineString(zip(xs, ys))
    if len(_PROJ_LINE_CACHE) > 2000:
        _PROJ_LINE_CACHE.clear()
        _PROJ_BUF_CACHE.clear()
    _PROJ_LINE_CACHE[key] = line
    return line


def _get_buffered_line(geojson: dict[str, Any], buffer_m: float) -> Any:
    gkey = _geom_key(geojson)
    key = (gkey, buffer_m)
    buf = _PROJ_BUF_CACHE.get(key)
    if buf is None:
        d_line = _project_line(geojson)
        buf = d_line.buffer(buffer_m)
        _PROJ_BUF_CACHE[key] = buf
    return buf


def _direction_cosine(line_a: LineString, line_b: LineString) -> float:
    ax0, ay0 = line_a.coords[0]
    ax1, ay1 = line_a.coords[-1]
    bx0, by0 = line_b.coords[0]
    bx1, by1 = line_b.coords[-1]
    vax, vay = ax1 - ax0, ay1 - ay0
    vbx, vby = bx1 - bx0, by1 - by0
    na = math.hypot(vax, vay)
    nb = math.hypot(vbx, vby)
    if na < 1.0 or nb < 1.0:
        return 1.0
    return (vax * vbx + vay * vby) / (na * nb)


def compute_route_overlap(
    driver_geojson: dict[str, Any],
    rider_geojson: dict[str, Any],
    buffer_m: float = 500.0,
) -> float:
    """Project routes to EPSG:32643, buffer driver polyline by 500m, return rider overlap ratio [0, 1]."""
    d_line = _project_line(driver_geojson)
    r_line = _project_line(rider_geojson)
    if r_line.length <= 1.0:
        return 0.0
    if _direction_cosine(d_line, r_line) < 0.25:
        return 0.0
    d_buf = _get_buffered_line(driver_geojson, buffer_m)
    db = d_buf.bounds
    rb = r_line.bounds
    if rb[2] < db[0] or rb[0] > db[2] or rb[3] < db[1] or rb[1] > db[3]:
        return 0.0
    inter = r_line.intersection(d_buf)
    return min(1.0, max(0.0, inter.length / r_line.length))


def _offices_compatible(
    office_a: dict[str, Any],
    office_b: dict[str, Any],
    max_cluster_km: float,
) -> bool:
    if office_a["id"] == office_b["id"]:
        return True
    dist = haversine_km(office_a["lat"], office_a["lon"], office_b["lat"], office_b["lon"])
    return dist <= max_cluster_km


def _estimate_detour(
    driver: dict[str, Any],
    rider: dict[str, Any],
    driver_route: dict[str, Any],
    office: dict[str, Any],
    allow_live: bool = False,
) -> tuple[float, float]:
    """Return (detour_min, total_detour_route_km) for driver -> rider pickup -> office."""
    pts = [
        (driver["home_lat"], driver["home_lon"]),
        (rider["home_lat"], rider["home_lon"]),
        (office["lat"], office["lon"]),
    ]
    detour_route = get_route(pts, allow_live=allow_live)
    base_dur = float(driver_route["duration_min"])
    detour_dur = float(detour_route["duration_min"])
    extra_min = max(0.0, round(detour_dur - base_dur, 1))
    return extra_min, float(detour_route["distance_km"])


def find_matches_for_rider(
    rider: dict[str, Any],
    all_commuters: list[dict[str, Any]],
    offices_map: dict[str, dict[str, Any]],
    routes_map: dict[str, dict[str, Any]],
    day: str = "Mon",
    allow_live_detour: bool = False,
) -> dict[str, Any]:
    """Run Steps 1-4 for one rider on a given weekday and return ranked matches or no-match reasons."""
    cfg = get_config()
    m_cfg = cfg["matching"]
    buffer_m = float(m_cfg["buffer_m"])
    min_overlap = float(m_cfg["min_overlap"])
    max_detour_min = float(m_cfg["max_detour_min"])
    max_detour_pct = float(m_cfg["max_detour_pct"])
    office_cluster_km = float(m_cfg["office_cluster_km"])
    weights = m_cfg["weights"]

    rider_days = _roster_days(rider["roster"])
    if day not in rider_days:
        return {
            "rider_id": rider["id"],
            "day": day,
            "matches": [],
            "no_match_reason": f"{rider['name']} is not scheduled in office on {day} (roster {rider['roster']}).",
            "suggestion": "Switch the day slider to an in-office day for this commuter.",
        }

    rider_office = offices_map[rider["office_id"]]
    rider_route = routes_map[rider["id"]]
    rider_depart = _to_minutes(rider["depart_time"])
    rider_flex = max(5, int(rider["flex_min"]))

    rejection_counts = {
        "no_seats": 0,
        "different_day": 0,
        "different_office": 0,
        "time_gap": 0,
        "women_only": 0,
        "low_overlap": 0,
        "detour_limit": 0,
    }

    prelim_cands: list[dict[str, Any]] = []
    for drv in all_commuters:
        if drv["id"] == rider["id"]:
            continue
        if int(drv["seats_available"]) <= 0:
            rejection_counts["no_seats"] += 1
            continue

        drv_days = _roster_days(drv["roster"])
        if day not in drv_days:
            rejection_counts["different_day"] += 1
            continue

        drv_office = offices_map[drv["office_id"]]
        if not _offices_compatible(drv_office, rider_office, office_cluster_km):
            rejection_counts["different_office"] += 1
            continue

        if (rider.get("women_only_pref") or drv.get("women_only_pref")) and (
            rider.get("gender") != "F" or drv.get("gender") != "F"
        ):
            rejection_counts["women_only"] += 1
            continue

        time_gap = abs(_to_minutes(drv["depart_time"]) - rider_depart)
        if time_gap > rider_flex:
            rejection_counts["time_gap"] += 1
            continue

        drv_route = routes_map[drv["id"]]
        overlap = compute_route_overlap(drv_route["geojson"], rider_route["geojson"], buffer_m=buffer_m)
        if overlap < min_overlap:
            rejection_counts["low_overlap"] += 1
            continue

        shared_days = len(rider_days & drv_days)
        union_days = len(rider_days | drv_days)
        roster_jaccard = shared_days / max(1, union_days)
        time_fit = max(0.0, 1.0 - (time_gap / rider_flex))
        trust = 1.0 if (drv["company"] == rider["company"] or drv.get("verified") or float(drv.get("rating", 4.0)) > 4.0) else 0.0

        prelim = (
            float(weights["overlap"]) * overlap
            + float(weights["time"]) * time_fit
            + float(weights["roster"]) * roster_jaccard
            + float(weights["trust"]) * trust
        )
        prelim_cands.append(
            {
                "driver": drv,
                "drv_route": drv_route,
                "drv_office": drv_office,
                "overlap": overlap,
                "time_gap": time_gap,
                "time_fit": time_fit,
                "shared_days": shared_days,
                "roster_jaccard": roster_jaccard,
                "trust": trust,
                "prelim": prelim,
            }
        )

    # Step 3: Detour check only for top 5 candidates per rider
    top5 = sorted(prelim_cands, key=lambda x: x["prelim"], reverse=True)[:5]
    matches: list[dict[str, Any]] = []

    for cand in top5:
        drv = cand["driver"]
        drv_route = cand["drv_route"]
        detour_min, detour_km = _estimate_detour(
            drv, rider, drv_route, cand["drv_office"], allow_live=allow_live_detour
        )
        max_allowed = max(max_detour_min, max_detour_pct * float(drv_route["duration_min"]))
        if detour_min > max_allowed:
            rejection_counts["detour_limit"] += 1
            continue

        detour_inv = max(0.0, 1.0 - (detour_min / max(1.0, max_allowed)))
        score_raw = (
            float(weights["overlap"]) * cand["overlap"]
            + float(weights["time"]) * cand["time_fit"]
            + float(weights["roster"]) * cand["roster_jaccard"]
            + float(weights["detour"]) * detour_inv
            + float(weights["trust"]) * cand["trust"]
        )
        score = round(score_raw * 100.0, 1)
        overlap_pct = round(cand["overlap"] * 100)
        shared_days = cand["shared_days"]
        time_gap = cand["time_gap"]

        why = (
            f"Route overlap {overlap_pct}%, detour {round(detour_min)} min, "
            f"{shared_days} shared days, leaves {time_gap} min apart"
        )
        matches.append(
            {
                "driver": drv["id"],
                "driver_name": drv["name"],
                "driver_company": drv["company"],
                "vehicle_type": drv["vehicle_type"],
                "verified": bool(drv.get("verified", True)),
                "rating": float(drv.get("rating", 4.5)),
                "score": score,
                "overlap_pct": overlap_pct,
                "detour_min": round(detour_min, 1),
                "detour_km": round(detour_km, 2),
                "shared_days": shared_days,
                "time_gap_min": time_gap,
                "seats_left": int(drv["seats_available"]),
                "pickup_zone": f"{rider['home_area']} junction (approx.)",
                "why": why,
            }
        )

    matches.sort(key=lambda x: x["score"], reverse=True)

    no_match_reason = None
    suggestion = None
    if not matches:
        if rejection_counts["time_gap"] > 0 and rejection_counts["low_overlap"] == 0:
            no_match_reason = (
                f"No match: departure {rider['depart_time']} (±{rider_flex}m) falls outside nearby drivers' windows."
            )
            suggestion = "No match: try a later time (08:10–08:45) or another day."
        elif rejection_counts["detour_limit"] > 0:
            no_match_reason = "Nearby drivers exceeded the maximum 10 min / 15% pickup detour threshold."
            suggestion = "Try a wider departure window or switch to Shuttle / First-Last Mile mode."
        elif rejection_counts["low_overlap"] > 0:
            no_match_reason = "Available drivers use a different feeder corridor (<60% route overlap inside 500 m buffer)."
            suggestion = "Check DBSCAN shuttle clusters or try another weekday."
        else:
            no_match_reason = f"No compatible driver with free seats heading to {rider['office_id']} on {day}."
            suggestion = "No match: try another day or wider departure window."

    return {
        "rider_id": rider["id"],
        "day": day,
        "matches": matches,
        "no_match_reason": no_match_reason,
        "suggestion": suggestion,
    }


def _dbscan_shuttles(
    leftovers: list[dict[str, Any]],
    offices_map: dict[str, dict[str, Any]],
    day: str,
    total_commuters: int,
) -> list[dict[str, Any]]:
    """Step 6: Cluster unmatched commuters per office using DBSCAN into shuttle pools."""
    cfg = get_config()
    s_cfg = cfg["shuttle"]
    if total_commuters <= 30:
        eps_km = float(s_cfg.get("sample_eps_km", 3.0))
        min_samples = int(s_cfg.get("sample_min_samples", 4))
    else:
        eps_km = float(s_cfg.get("eps_km", 1.2))
        min_samples = int(s_cfg.get("min_samples", 8))

    shuttles: list[dict[str, Any]] = []
    by_office: dict[str, list[dict[str, Any]]] = {}
    for c in leftovers:
        if day in _roster_days(c["roster"]):
            by_office.setdefault(c["office_id"], []).append(c)

    stops = load_stops()
    shuttle_idx = 1

    for oid, group in by_office.items():
        if len(group) < min_samples:
            continue
        coords_rad = np.radians([[c["home_lat"], c["home_lon"]] for c in group])
        eps_rad = eps_km / 6371.0
        labels = DBSCAN(eps=eps_rad, min_samples=min_samples, metric="haversine").fit_predict(coords_rad)

        clusters: dict[int, list[dict[str, Any]]] = {}
        for c, lbl in zip(group, labels):
            if lbl == -1:
                continue
            clusters.setdefault(int(lbl), []).append(c)

        office = offices_map[oid]
        for lbl, members in clusters.items():
            # Cap shuttle size at 12 for realistic tempo-traveller / mini-bus capacity
            members_capped = members[:12]
            c_lat = sum(m["home_lat"] for m in members_capped) / len(members_capped)
            c_lon = sum(m["home_lon"] for m in members_capped) / len(members_capped)

            # Snap pickup point to nearest arterial stop within 2.5 km, else cluster centroid
            nearest_stop = min(
                stops,
                key=lambda st: haversine_km(c_lat, c_lon, st["lat"], st["lon"]),
            )
            if haversine_km(c_lat, c_lon, nearest_stop["lat"], nearest_stop["lon"]) <= 2.5:
                pickup_pt = (nearest_stop["lat"], nearest_stop["lon"])
                pickup_label = f"{nearest_stop['name']} (snapped)"
            else:
                pickup_pt = (round(c_lat, 4), round(c_lon, 4))
                pickup_label = f"{members_capped[0]['home_area']} shuttle hub (approx.)"

            s_route = get_route([pickup_pt, (office["lat"], office["lon"])], allow_live=False)
            shared_set = set.intersection(*[_roster_days(m["roster"]) for m in members_capped])
            core_days = [d for d in DAY_NAMES if d in shared_set]

            shuttles.append(
                {
                    "id": f"SH-{day}-{oid}-{shuttle_idx:02d}",
                    "day": day,
                    "mode": "shuttle",
                    "office_id": oid,
                    "driver_id": None,
                    "driver_name": f"Tech Park Shuttle #{shuttle_idx}",
                    "member_ids": [m["id"] for m in members_capped],
                    "member_names": [m["name"] for m in members_capped],
                    "pickup_order": [pickup_label],
                    "pickup_points": [{"lat": pickup_pt[0], "lon": pickup_pt[1], "label": pickup_label}],
                    "total_km": float(s_route["distance_km"]),
                    "detour_min": 4.0,
                    "score": 82.0,
                    "shuttle_capacity": 12,
                    "seats_left": max(0, 12 - len(members_capped)),
                    "shared_days": max(1, len(core_days)),
                    "core_days": core_days or [day],
                    "stability": f"{len(core_days)} core day(s)" if core_days else f"{day} demand cluster",
                    "route_geojson": s_route["geojson"],
                    "status": "suggested",
                }
            )
            shuttle_idx += 1

    return shuttles


def build_pools_for_day(
    all_commuters: list[dict[str, Any]],
    offices_map: dict[str, dict[str, Any]],
    routes_map: dict[str, dict[str, Any]],
    day: str = "Mon",
) -> list[dict[str, Any]]:
    """Step 5 & 6: Build greedy roster-aware car/bike pools and DBSCAN shuttle clusters for a day."""
    cfg = get_config()
    max_car_occ = int(cfg["matching"]["max_car_occupancy"])
    max_detour_min = float(cfg["matching"]["max_detour_min"])
    max_detour_pct = float(cfg["matching"]["max_detour_pct"])

    present = [c for c in all_commuters if day in _roster_days(c["roster"])]
    drivers = [c for c in present if int(c["seats_available"]) > 0]
    riders = [c for c in present if int(c["seats_available"]) == 0]

    # Sort drivers by seats desc and route length desc (Section 5.1 Step 5)
    drivers.sort(
        key=lambda d: (int(d["seats_available"]), float(routes_map[d["id"]]["distance_km"])),
        reverse=True,
    )

    # Precompute rider matches for this day
    rider_scores: dict[str, dict[str, dict[str, Any]]] = {}
    for r in riders:
        res = find_matches_for_rider(r, present, offices_map, routes_map, day=day, allow_live_detour=False)
        for m in res["matches"]:
            rider_scores.setdefault(m["driver"], {})[r["id"]] = m

    assigned_riders: set[str] = set()
    pools: list[dict[str, Any]] = []

    for drv in drivers:
        cand_map = rider_scores.get(drv["id"], {})
        if not cand_map:
            continue

        # Max riders = min(driver.seats_available, max_car_occupancy - 1)
        max_riders = min(int(drv["seats_available"]), max_car_occ - 1)
        if drv["vehicle_type"] == "bike":
            max_riders = min(int(drv["seats_available"]), 1)

        ranked_rids = sorted(
            [rid for rid in cand_map if rid not in assigned_riders],
            key=lambda rid: cand_map[rid]["score"],
            reverse=True,
        )
        if not ranked_rids:
            continue

        chosen: list[dict[str, Any]] = []
        drv_route = routes_map[drv["id"]]
        office = offices_map[drv["office_id"]]
        max_allowed = max(max_detour_min, max_detour_pct * float(drv_route["duration_min"]))

        for rid in ranked_rids:
            if len(chosen) >= max_riders:
                break
            r_obj = next(x for x in riders if x["id"] == rid)
            trial_members = chosen + [r_obj]

            # Order pickups by distance from driver origin -> office
            trial_members.sort(
                key=lambda m: haversine_km(drv["home_lat"], drv["home_lon"], m["home_lat"], m["home_lon"])
            )
            pts = (
                [(drv["home_lat"], drv["home_lon"])]
                + [(m["home_lat"], m["home_lon"]) for m in trial_members]
                + [(office["lat"], office["lon"])]
            )
            multi_route = get_route(pts, allow_live=False)
            extra_min = max(0.0, float(multi_route["duration_min"]) - float(drv_route["duration_min"]))
            if extra_min <= max_allowed * 1.35 or len(chosen) == 0 and extra_min <= max_allowed:
                chosen = trial_members

        if not chosen:
            continue

        for m in chosen:
            assigned_riders.add(m["id"])

        member_objs = [drv] + chosen
        pts = (
            [(drv["home_lat"], drv["home_lon"])]
            + [(m["home_lat"], m["home_lon"]) for m in chosen]
            + [(office["lat"], office["lon"])]
        )
        pool_route = get_route(pts, allow_live=False)
        detour_min = max(0.0, round(float(pool_route["duration_min"]) - float(drv_route["duration_min"]), 1))

        shared_set = set.intersection(*[_roster_days(m["roster"]) for m in member_objs])
        core_days = [d for d in DAY_NAMES if d in shared_set]
        avg_score = round(sum(cand_map[m["id"]]["score"] for m in chosen) / len(chosen), 1)
        pickup_zones = [f"{drv['home_area']} (Start)"] + [f"{m['home_area']} (approx.)" for m in chosen]

        pools.append(
            {
                "id": f"PL-{day}-{drv['id']}",
                "day": day,
                "mode": "bike" if drv["vehicle_type"] == "bike" else "car",
                "office_id": drv["office_id"],
                "driver_id": drv["id"],
                "driver_name": drv["name"],
                "member_ids": [m["id"] for m in member_objs],
                "member_names": [m["name"] for m in member_objs],
                "pickup_order": pickup_zones,
                "total_km": float(pool_route["distance_km"]),
                "detour_min": detour_min,
                "score": avg_score,
                "seats_left": max(0, max_riders - len(chosen)),
                "shared_days": len(core_days),
                "core_days": core_days,
                "stability": f"{len(core_days)} core days ({', '.join(core_days)})" if core_days else f"Valid on {day}",
                "route_geojson": pool_route["geojson"],
                "status": "suggested",
            }
        )

    leftovers = [r for r in riders if r["id"] not in assigned_riders]
    shuttles = _dbscan_shuttles(leftovers, offices_map, day=day, total_commuters=len(all_commuters))
    return pools + shuttles


def compute_first_last_mile(
    commuter: dict[str, Any],
    office: dict[str, Any],
    solo_route: dict[str, Any],
) -> dict[str, Any]:
    """Step 7: Compare home -> metro/bus stop (e-scooter) -> office stop vs solo car driving."""
    cfg = get_config()
    flm = cfg["first_last_mile"]
    em = cfg["emissions_kg_per_km"]
    max_home_km = float(flm["home_to_stop_km"])
    max_off_km = float(flm["stop_to_office_km"])

    stops = load_stops()
    home_cands = [
        (s, haversine_km(commuter["home_lat"], commuter["home_lon"], s["lat"], s["lon"]))
        for s in stops
    ]
    home_cands = [item for item in home_cands if item[1] <= max_home_km]
    off_cands = [
        (s, haversine_km(office["lat"], office["lon"], s["lat"], s["lon"]))
        for s in stops
    ]
    off_cands = [item for item in off_cands if item[1] <= max_off_km]

    best_pair = None
    best_total_km = 1e9
    for hs, hd in home_cands:
        for os_, od in off_cands:
            if hs["line"] == os_["line"] and hs["id"] != os_["id"]:
                transit_km = haversine_km(hs["lat"], hs["lon"], os_["lat"], os_["lon"]) * 1.15
                tot = hd + transit_km + od
                if tot < best_total_km:
                    best_total_km = tot
                    best_pair = (hs, hd, os_, od, transit_km)

    solo_km = float(solo_route["distance_km"])
    solo_min = float(solo_route["duration_min"])
    solo_co2 = round(solo_km * float(em["car_petrol"]), 2)

    if not best_pair:
        return {
            "available": False,
            "reason": f"No transit stop pair on the same line within {max_home_km} km of home and {max_off_km} km of {office['id']}.",
            "driving": {"distance_km": solo_km, "duration_min": solo_min, "co2_kg": solo_co2},
        }

    hs, hd, os_, od, transit_km = best_pair
    scooter_km = round(hd + od, 2)
    transit_km = round(transit_km, 2)
    # E-scooter ~16 km/h, Metro/express bus ~32 km/h + 5 min transfer
    flm_min = round((scooter_km / 16.0) * 60.0 + (transit_km / 32.0) * 60.0 + 5.0, 1)
    transit_factor = float(em["metro"] if hs["type"] == "metro" else em["shuttle"])
    flm_co2 = round(scooter_km * float(em["escooter"]) + transit_km * transit_factor, 2)

    return {
        "available": True,
        "line": hs["line"],
        "board_stop": {**hs, "distance_km": round(hd, 2)},
        "alight_stop": {**os_, "distance_km": round(od, 2)},
        "scooter_km": scooter_km,
        "transit_km": transit_km,
        "door_to_door_min": flm_min,
        "co2_kg": flm_co2,
        "driving": {"distance_km": solo_km, "duration_min": solo_min, "co2_kg": solo_co2},
        "co2_saved_kg": round(max(0.0, solo_co2 - flm_co2), 2),
        "time_diff_min": round(flm_min - solo_min, 1),
    }


def preload_commuter_routes(
    commuters: list[dict[str, Any]],
    offices_map: dict[str, dict[str, Any]],
    allow_live: bool = False,
) -> dict[str, dict[str, Any]]:
    """Return {commuter_id: route_dict} for all commuters using cached routes.json."""
    routes_map: dict[str, dict[str, Any]] = {}
    for c in commuters:
        off = offices_map[c["office_id"]]
        routes_map[c["id"]] = get_cached_commuter_route(
            c["id"],
            (c["home_lat"], c["home_lon"]),
            (off["lat"], off["lon"]),
            allow_live=allow_live,
        )
    return routes_map
