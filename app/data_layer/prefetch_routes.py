"""Pre-fetch OSRM routes for the 24 hero scenarios and cache all 300 commuter routes to data/routes.json."""

from __future__ import annotations

import time

from app.data_layer.seed_data import OFFICES, ensure_seed_files, generate_mock_commuters
from app.routing.router_client import get_route, save_cache


def main() -> None:
    ensure_seed_files()
    offices_map = {o["id"]: o for o in OFFICES}
    commuters = generate_mock_commuters(total=300, include_sample_24=True, seed=42)

    live_ok = 0
    fallback_ok = 0
    for idx, c in enumerate(commuters):
        off = offices_map[c["office_id"]]
        # Fetch live OSRM for the 24 key scenario commuters + sample pocket leads, then use fast cached/corridor routes
        allow_live = idx < 24
        res = get_route(
            [(c["home_lat"], c["home_lon"]), (off["lat"], off["lon"])],
            commuter_id=c["id"],
            allow_live=allow_live,
        )
        if res["source"] == "osrm":
            live_ok += 1
        else:
            fallback_ok += 1
        if allow_live:
            time.sleep(0.15)

    save_cache()
    print(f"Prefetch complete: live_osrm={live_ok}, corridor_cached={fallback_ok}, total={len(commuters)}")


if __name__ == "__main__":
    main()
