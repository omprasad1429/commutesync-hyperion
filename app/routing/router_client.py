"""OSRM / OpenRouteService / Nominatim client with persistent routes.json cache and offline fallback."""

from __future__ import annotations

import json
import math
import os
import threading
from pathlib import Path
from typing import Any

import httpx

from app.data_layer.config_loader import BASE_DIR, get_config

_CACHE_LOCK = threading.Lock()
_ROUTES_CACHE: dict[str, Any] | None = None
_LAST_ROUTING_STATUS: dict[str, Any] = {
    "degraded": False,
    "provider": "cache",
    "message": "Using cached road routes",
}

# Pre-seeded Bengaluru places for instant geocoding fallback (Section 3.3)
BENGALURU_PLACES: list[dict[str, Any]] = [
    {"name": "Bellandur Junction, Bengaluru", "lat": 12.9278, "lon": 77.6762},
    {"name": "Marathahalli Bridge, Bengaluru", "lat": 12.9569, "lon": 77.7011},
    {"name": "Embassy Tech Village (ETV), ORR", "lat": 12.9358, "lon": 77.6950},
    {"name": "Manyata Tech Park (MNY), Hebbal", "lat": 13.0475, "lon": 77.6205},
    {"name": "Electronic City Phase 1 (ECP1)", "lat": 12.8456, "lon": 77.6603},
    {"name": "Bagmane Tech Park (BGM), CV Raman Nagar", "lat": 12.9840, "lon": 77.6620},
    {"name": "HSR Layout Sector 2, Bengaluru", "lat": 12.9116, "lon": 77.6474},
    {"name": "Silk Board Junction, Bengaluru", "lat": 12.9177, "lon": 77.6230},
    {"name": "Hebbal Flyover, Bengaluru", "lat": 13.0358, "lon": 77.5970},
    {"name": "Yelahanka New Town, Bengaluru", "lat": 13.1007, "lon": 77.5963},
    {"name": "Hennur Cross, Bengaluru", "lat": 13.0392, "lon": 77.6368},
    {"name": "Whitefield ITPL, Bengaluru", "lat": 12.9698, "lon": 77.7500},
    {"name": "Indiranagar 100ft Rd, Bengaluru", "lat": 12.9784, "lon": 77.6408},
    {"name": "BTM Layout 2nd Stage, Bengaluru", "lat": 12.9168, "lon": 77.6104},
    {"name": "Jayanagar 4th Block, Bengaluru", "lat": 12.9310, "lon": 77.5840},
    {"name": "Singasandra Hosur Rd, Bengaluru", "lat": 12.8832, "lon": 77.6422},
    {"name": "Koramangala Sony Signal, Bengaluru", "lat": 12.9352, "lon": 77.6245},
    {"name": "Kasavanahalli Sarjapur Rd, Bengaluru", "lat": 12.9103, "lon": 77.6702},
]

# Corridor arterial spine waypoints so fallback/synthetic routes align along real Bengaluru roads
CORRIDOR_ANCHORS: dict[str, list[tuple[float, float]]] = {
    "ETV": [
        (12.9177, 77.6230),  # Silk Board
        (12.9212, 77.6644),  # Iblur
        (12.9278, 77.6762),  # Bellandur Gate
        (12.9358, 77.6950),  # ETV
        (12.9569, 77.7011),  # Marathahalli
    ],
    "MNY": [
        (13.1007, 77.5963),  # Yelahanka
        (13.0630, 77.5920),  # Kodigehalli
        (13.0358, 77.5970),  # Hebbal
        (13.0475, 77.6205),  # Manyata
    ],
    "ECP1": [
        (12.9177, 77.6230),  # Silk Board
        (12.9041, 77.6248),  # Bommanahalli
        (12.8832, 77.6422),  # Singasandra
        (12.8456, 77.6603),  # ECP1
    ],
    "BGM": [
        (12.9784, 77.6408),  # Indiranagar
        (12.9840, 77.6620),  # BGM
    ],
}


def _cache_path() -> Path:
    cfg = get_config()
    rel = cfg["routing"]["cache_file"]
    p = BASE_DIR / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _load_cache() -> dict[str, Any]:
    global _ROUTES_CACHE
    with _CACHE_LOCK:
        if _ROUTES_CACHE is not None:
            return _ROUTES_CACHE
        path = _cache_path()
        if path.exists():
            with open(path, "r", encoding="utf-8") as fh:
                _ROUTES_CACHE = json.load(fh)
        else:
            _ROUTES_CACHE = {"routes": {}, "detours": {}}
        _ROUTES_CACHE.setdefault("routes", {})
        _ROUTES_CACHE.setdefault("detours", {})
        return _ROUTES_CACHE


def save_cache() -> None:
    cache = _load_cache()
    path = _cache_path()
    with _CACHE_LOCK:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(cache, fh)


def get_routing_status() -> dict[str, Any]:
    return dict(_LAST_ROUTING_STATUS)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _route_key(points: list[tuple[float, float]]) -> str:
    return "->".join(f"{lat:.4f},{lon:.4f}" for lat, lon in points)


def _closest_corridor_points(
    start: tuple[float, float], end: tuple[float, float]
) -> list[tuple[float, float]]:
    """Build a realistic multi-point corridor polyline when live OSRM is unavailable."""
    # Pick closest office spine based on end coordinate
    best_oid = None
    best_dist = 999.0
    for oid, anchors in CORRIDOR_ANCHORS.items():
        end_anchor = anchors[-1] if oid != "ETV" else (12.9358, 77.6950)
        d = haversine_km(end[0], end[1], end_anchor[0], end_anchor[1])
        if d < best_dist:
            best_dist = d
            best_oid = oid

    coords: list[tuple[float, float]] = [start]
    if best_oid and best_dist < 3.0:
        # Special case: Whitefield -> ETV goes via Varthur / Marathahalli feeder (poor overlap with Bellandur!)
        if best_oid == "ETV" and start[1] > 77.725:
            coords.extend([(12.9585, 77.7340), (12.9480, 77.7160), (12.9385, 77.7020)])
        elif best_oid == "ETV" and start[0] > 12.965:
            # Indiranagar -> ETV via Old Airport Rd / Marathahalli
            coords.extend([(12.9600, 77.6650), (12.9569, 77.7011)])
        elif best_oid == "ETV" and start[1] <= 77.695 and start[0] < 12.945:
            # Bellandur / HSR / Sarjapur -> ORR Eastbound -> ETV
            if start[1] < 77.665:
                coords.append((12.9212, 77.6644))  # Iblur
            coords.append((12.9278, 77.6762))  # Bellandur Gate
            coords.append((12.9310, 77.6845))  # Ecospace
        elif best_oid == "ETV" and start[0] >= 12.945 and start[1] <= 77.725:
            # Marathahalli -> ORR Southbound -> ETV
            coords.append((12.9505, 77.6995))
            coords.append((12.9412, 77.6978))
        elif best_oid == "MNY":
            if start[1] > 77.625:  # Hennur / Thanisandra side feeder
                coords.extend([(13.0440, 77.6305)])
            else:  # Yelahanka / Hebbal Bellary Rd spine
                if start[0] > 13.075:
                    coords.append((13.0630, 77.5920))
                if start[0] > 13.040 or start[0] < 13.038:
                    coords.append((13.0358, 77.5970))
        elif best_oid == "ECP1":
            if start[0] > 12.912:
                coords.append((12.9177, 77.6230))  # Silk Board
            if start[0] > 12.898:
                coords.append((12.9041, 77.6248))  # Bommanahalli
            if start[0] > 12.878:
                coords.append((12.8832, 77.6422))  # Singasandra
    coords.append(end)

    # Interpolate smooth intermediate vertices every ~0.4 km for accurate 500m buffering
    dense: list[tuple[float, float]] = []
    for i in range(len(coords) - 1):
        a, b = coords[i], coords[i + 1]
        seg_km = haversine_km(a[0], a[1], b[0], b[1])
        steps = max(2, int(seg_km / 0.35))
        for s in range(steps):
            t = s / steps
            dense.append((round(a[0] + (b[0] - a[0]) * t, 5), round(a[1] + (b[1] - a[1]) * t, 5)))
    dense.append((round(coords[-1][0], 5), round(coords[-1][1], 5)))
    return dense


def _synthetic_route(points: list[tuple[float, float]]) -> dict[str, Any]:
    all_coords: list[tuple[float, float]] = []
    for idx in range(len(points) - 1):
        seg = _closest_corridor_points(points[idx], points[idx + 1])
        if idx > 0 and seg:
            seg = seg[1:]
        all_coords.extend(seg)

    dist_km = 0.0
    for i in range(len(all_coords) - 1):
        dist_km += haversine_km(all_coords[i][0], all_coords[i][1], all_coords[i + 1][0], all_coords[i + 1][1])
    # Bengaluru peak-hour speed ~19 km/h + ~1.18 road sinuosity adjustment
    road_km = round(max(0.8, dist_km * 1.12), 2)
    duration_min = round((road_km / 19.5) * 60.0, 1)

    return {
        "geojson": {
            "type": "LineString",
            "coordinates": [[lon, lat] for lat, lon in all_coords],
        },
        "distance_km": road_km,
        "duration_min": duration_min,
        "source": "cache_fallback",
    }


def _call_osrm(points: list[tuple[float, float]], timeout_s: float) -> dict[str, Any] | None:
    base_url = os.getenv("OSRM_BASE_URL", "https://router.project-osrm.org").rstrip("/")
    coord_str = ";".join(f"{lon},{lat}" for lat, lon in points)
    url = f"{base_url}/route/v1/driving/{coord_str}?overview=full&geometries=geojson"
    try:
        with httpx.Client(timeout=timeout_s) as client:
            resp = client.get(url, headers={"User-Agent": "CommuteSync-Hyperion2026/1.0"})
            if resp.status_code != 200:
                return None
            data = resp.json()
            routes = data.get("routes") or []
            if not routes:
                return None
            r0 = routes[0]
            return {
                "geojson": r0["geometry"],
                "distance_km": round(r0["distance"] / 1000.0, 2),
                "duration_min": round(r0["duration"] / 60.0, 1),
                "source": "osrm",
            }
    except Exception:
        return None


def _call_ors(points: list[tuple[float, float]], timeout_s: float) -> dict[str, Any] | None:
    api_key = os.getenv("ORS_API_KEY", "").strip()
    if not api_key:
        return None
    url = "https://api.openrouteservice.org/v2/directions/driving-car/geojson"
    body = {"coordinates": [[lon, lat] for lat, lon in points]}
    try:
        with httpx.Client(timeout=timeout_s) as client:
            resp = client.post(
                url,
                json=body,
                headers={"Authorization": api_key, "Content-Type": "application/json"},
            )
            if resp.status_code != 200:
                return None
            data = resp.json()
            feat = (data.get("features") or [])[0]
            summary = feat["properties"]["summary"]
            return {
                "geojson": feat["geometry"],
                "distance_km": round(summary["distance"] / 1000.0, 2),
                "duration_min": round(summary["duration"] / 60.0, 1),
                "source": "ors",
            }
    except Exception:
        return None


def get_route(
    points: list[tuple[float, float]],
    commuter_id: str | None = None,
    allow_live: bool = True,
    force_offline: bool = False,
) -> dict[str, Any]:
    """Fetch a route from routes.json cache, OSRM, ORS, or deterministic corridor fallback."""
    global _LAST_ROUTING_STATUS
    cfg = get_config()
    timeout_s = float(cfg["routing"].get("timeout_s", 8))
    cache = _load_cache()
    key = _route_key(points)

    # 1. Check commuter_id or coordinate-key cache
    if commuter_id and commuter_id in cache["routes"]:
        cached = dict(cache["routes"][commuter_id])
        _LAST_ROUTING_STATUS = {
            "degraded": cached.get("source") == "cache_fallback",
            "provider": cached.get("source", "cache"),
            "message": (
                "Routing API offline; using cached corridor fallback routes."
                if cached.get("source") == "cache_fallback"
                else "Serving pre-cached OSRM/road routes."
            ),
        }
        return cached

    if key in cache["detours"]:
        cached = dict(cache["detours"][key])
        _LAST_ROUTING_STATUS = {
            "degraded": cached.get("source") == "cache_fallback",
            "provider": cached.get("source", "cache"),
            "message": "Serving cached detour route.",
        }
        return cached

    # 2. Try live OSRM / ORS if allowed and not forced offline
    result: dict[str, Any] | None = None
    if allow_live and not force_offline:
        provider = cfg["routing"].get("provider", "osrm")
        if provider == "ors":
            result = _call_ors(points, timeout_s) or _call_osrm(points, timeout_s)
        else:
            result = _call_osrm(points, timeout_s) or _call_ors(points, timeout_s)

    if result is not None:
        _LAST_ROUTING_STATUS = {
            "degraded": False,
            "provider": result["source"],
            "message": f"Live route fetched via {result['source'].upper()} and cached.",
        }
    else:
        result = _synthetic_route(points)
        _LAST_ROUTING_STATUS = {
            "degraded": True,
            "provider": "cache_fallback",
            "message": "Live routing API unavailable; using cached Bengaluru corridor fallback.",
        }

    # Persist to in-memory cache; only flush to disk when a real live route was fetched
    with _CACHE_LOCK:
        if commuter_id and len(points) == 2:
            cache["routes"][commuter_id] = result
        else:
            cache["detours"][key] = result
    if result["source"] in ("osrm", "ors"):
        save_cache()
    return result


def get_cached_commuter_route(commuter_id: str, start: tuple[float, float], end: tuple[float, float], allow_live: bool = False) -> dict[str, Any]:
    """Return cached commuter route, falling back to corridor synthetic or live OSRM."""
    return get_route([start, end], commuter_id=commuter_id, allow_live=allow_live)


def geocode_place(query: str) -> list[dict[str, Any]]:
    """Geocode Bengaluru place using Nominatim with pre-seeded place list fallback."""
    q = query.strip().lower()
    if not q:
        return BENGALURU_PLACES[:8]

    local_matches = [p for p in BENGALURU_PLACES if q in p["name"].lower()]
    if local_matches:
        return local_matches

    try:
        with httpx.Client(timeout=5.0) as client:
            resp = client.get(
                "https://nominatim.openstreetmap.org/search",
                params={"q": f"{query}, Bengaluru, India", "format": "json", "limit": 5},
                headers={"User-Agent": "CommuteSync-Hyperion2026/1.0"},
            )
            if resp.status_code == 200:
                items = resp.json()
                if items:
                    return [
                        {
                            "name": it.get("display_name", query),
                            "lat": float(it["lat"]),
                            "lon": float(it["lon"]),
                        }
                        for it in items
                    ]
    except Exception:
        pass

    return BENGALURU_PLACES[:5]
