"""CO2 sustainability impact calculator and ESG export module (Section 5.2)."""

from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.data_layer.config_loader import get_config
from app.data_layer.database import CommuterModel, ImpactLogModel, OfficeModel, PoolModel


def compute_pool_co2(
    pool: dict[str, Any],
    solo_distances_km: dict[str, float],
) -> dict[str, Any]:
    """Compute baseline, pooled, saved CO2 kg, cars removed, and equivalents for one pool."""
    cfg = get_config()
    emissions = cfg["emissions_kg_per_km"]
    eq = cfg["equivalents"]

    car_factor = float(emissions["car_petrol"])
    shuttle_factor = float(emissions["shuttle"])
    tree_kg = float(eq["kg_co2_per_tree_year"])
    petrol_kg = float(eq["kg_co2_per_litre_petrol"])

    members: list[str] = pool.get("member_ids", [])
    baseline_km = sum(float(solo_distances_km.get(mid, 12.0)) for mid in members)
    baseline_kg = baseline_km * car_factor

    total_km = float(pool.get("total_km", 0.0))
    mode = pool.get("mode", "car")
    if mode == "shuttle":
        pooled_kg = total_km * shuttle_factor * max(1, len(members))
    elif mode == "bike":
        pooled_kg = total_km * float(emissions.get("ebike", 0.01)) * 2.0
    else:
        pooled_kg = total_km * car_factor

    saved_kg = max(0.0, baseline_kg - pooled_kg)
    cars_removed = max(0, len(members) - 1)
    shared_days = max(1, int(pool.get("shared_days", 3)))
    annual_saved_kg = saved_kg * min(shared_days, 5) * 50

    return {
        "pool_id": pool["id"],
        "day": pool.get("day", "Mon"),
        "mode": mode,
        "members_count": len(members),
        "baseline_kg": round(baseline_kg, 2),
        "pooled_kg": round(pooled_kg, 2),
        "saved_kg": round(saved_kg, 2),
        "annual_saved_kg": round(annual_saved_kg, 1),
        "cars_removed": cars_removed,
        "trees_year": round(saved_kg / tree_kg, 2),
        "annual_trees_year": round(annual_saved_kg / tree_kg, 1),
        "petrol_litres": round(saved_kg / petrol_kg, 2),
    }


def record_accepted_pool_impact(
    db: Session,
    pool: PoolModel,
    solo_distances_km: dict[str, float],
) -> tuple[ImpactLogModel, bool]:
    """Record accepted pool impact exactly once per (pool_id, day). Returns (record, created)."""
    existing = (
        db.query(ImpactLogModel)
        .filter(ImpactLogModel.pool_id == pool.id, ImpactLogModel.day == pool.day)
        .first()
    )
    if existing:
        return existing, False

    member_ids = json.loads(pool.member_ids)
    calc = compute_pool_co2(
        {
            "id": pool.id,
            "day": pool.day,
            "mode": pool.mode,
            "member_ids": member_ids,
            "total_km": pool.total_km,
            "shared_days": pool.shared_days,
        },
        solo_distances_km,
    )
    entry = ImpactLogModel(
        pool_id=pool.id,
        day=pool.day,
        baseline_kg=calc["baseline_kg"],
        pooled_kg=calc["pooled_kg"],
        saved_kg=calc["saved_kg"],
        cars_removed=calc["cars_removed"],
        recorded_at=datetime.now(timezone.utc).isoformat(),
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry, True


def aggregate_impact(
    db: Session,
    pools_for_day: list[dict[str, Any]],
    solo_distances_km: dict[str, float],
    scope: str = "park",
    day: str = "Mon",
    include_potential: bool = True,
) -> dict[str, Any]:
    """Aggregate estimated CO2 impact across park, company, person, or pool scope."""
    cfg = get_config()
    emissions = cfg["emissions_kg_per_km"]
    eq = cfg["equivalents"]
    tree_kg = float(eq["kg_co2_per_tree_year"])
    petrol_kg = float(eq["kg_co2_per_litre_petrol"])

    commuters = {c.id: c for c in db.query(CommuterModel).all()}
    offices = {o.id: o for o in db.query(OfficeModel).all()}
    accepted_logs = db.query(ImpactLogModel).filter(ImpactLogModel.day == day).all()
    accepted_by_pool = {log.pool_id: log for log in accepted_logs}

    # Accepted impact (confirmed) + potential impact from active pools for the day
    accepted_baseline = sum(l.baseline_kg for l in accepted_logs)
    accepted_pooled = sum(l.pooled_kg for l in accepted_logs)
    accepted_saved = sum(l.saved_kg for l in accepted_logs)
    accepted_cars = sum(l.cars_removed for l in accepted_logs)

    pool_metrics: list[dict[str, Any]] = []
    for p in pools_for_day:
        if p["id"] in accepted_by_pool:
            log = accepted_by_pool[p["id"]]
            m = {
                "pool_id": p["id"],
                "day": day,
                "mode": p.get("mode", "car"),
                "members_count": len(p.get("member_ids", [])),
                "baseline_kg": round(log.baseline_kg, 2),
                "pooled_kg": round(log.pooled_kg, 2),
                "saved_kg": round(log.saved_kg, 2),
                "cars_removed": log.cars_removed,
                "accepted": True,
            }
        else:
            c = compute_pool_co2(p, solo_distances_km)
            m = {**c, "accepted": False}
        m["office_id"] = p.get("office_id")
        m["member_ids"] = p.get("member_ids", [])
        pool_metrics.append(m)

    active_list = pool_metrics if include_potential else [m for m in pool_metrics if m["accepted"]]
    total_baseline = sum(m["baseline_kg"] for m in active_list)
    total_pooled = sum(m["pooled_kg"] for m in active_list)
    total_saved = sum(m["saved_kg"] for m in active_list)
    total_cars = sum(m["cars_removed"] for m in active_list)

    # Breakdown by requested scope
    items: list[dict[str, Any]] = []
    company_stats: dict[str, dict[str, Any]] = {}
    for m in active_list:
        m_count = max(1, len(m["member_ids"]))
        for mid in m["member_ids"]:
            comm = commuters.get(mid)
            if not comm:
                continue
            comp = comm.company
            bucket = company_stats.setdefault(
                comp,
                {
                    "name": comp,
                    "baseline_kg": 0.0,
                    "pooled_kg": 0.0,
                    "saved_kg": 0.0,
                    "cars_removed": 0.0,
                    "participants": 0,
                },
            )
            bucket["baseline_kg"] += m["baseline_kg"] / m_count
            bucket["pooled_kg"] += m["pooled_kg"] / m_count
            bucket["saved_kg"] += m["saved_kg"] / m_count
            bucket["cars_removed"] += m["cars_removed"] / m_count
            bucket["participants"] += 1

    leaderboard = sorted(
        [
            {
                "company": v["name"],
                "baseline_kg": round(v["baseline_kg"], 2),
                "pooled_kg": round(v["pooled_kg"], 2),
                "saved_kg": round(v["saved_kg"], 2),
                "cars_removed": round(v["cars_removed"], 1),
                "participants": v["participants"],
            }
            for v in company_stats.values()
        ],
        key=lambda x: x["saved_kg"],
        reverse=True,
    )

    if scope == "pool":
        items = pool_metrics
    elif scope == "company":
        items = leaderboard
    elif scope == "person":
        person_rows = []
        for m in active_list:
            m_count = max(1, len(m["member_ids"]))
            for mid in m["member_ids"]:
                c = commuters.get(mid)
                if not c:
                    continue
                person_rows.append(
                    {
                        "commuter_id": mid,
                        "name": c.name,
                        "company": c.company,
                        "pool_id": m["pool_id"],
                        "baseline_kg": round(m["baseline_kg"] / m_count, 2),
                        "pooled_kg": round(m["pooled_kg"] / m_count, 2),
                        "saved_kg": round(m["saved_kg"] / m_count, 2),
                    }
                )
        items = sorted(person_rows, key=lambda x: x["saved_kg"], reverse=True)
    else:  # park
        park_buckets: dict[str, dict[str, Any]] = {}
        for m in active_list:
            oid = m.get("office_id") or "ALL"
            off = offices.get(oid)
            label = off.tech_park if off else oid
            b = park_buckets.setdefault(
                oid,
                {
                    "office_id": oid,
                    "tech_park": label,
                    "baseline_kg": 0.0,
                    "pooled_kg": 0.0,
                    "saved_kg": 0.0,
                    "cars_removed": 0,
                    "pools_count": 0,
                },
            )
            b["baseline_kg"] += m["baseline_kg"]
            b["pooled_kg"] += m["pooled_kg"]
            b["saved_kg"] += m["saved_kg"]
            b["cars_removed"] += m["cars_removed"]
            b["pools_count"] += 1
        items = [
            {
                **v,
                "baseline_kg": round(v["baseline_kg"], 2),
                "pooled_kg": round(v["pooled_kg"], 2),
                "saved_kg": round(v["saved_kg"], 2),
            }
            for v in park_buckets.values()
        ]

    # Annual projection assuming 3 office days/week * 50 weeks
    annual_saved_kg = total_saved * 150
    return {
        "scope": scope,
        "day": day,
        "disclaimer": "Estimated CO2 avoided in our sample dataset (all data fictional).",
        "assumptions": {
            "car_petrol_kg_per_km": emissions["car_petrol"],
            "shuttle_kg_per_pkm": emissions["shuttle"],
            "metro_kg_per_pkm": emissions["metro"],
            "escooter_kg_per_km": emissions["escooter"],
            "kg_co2_per_tree_year": tree_kg,
            "kg_co2_per_litre_petrol": petrol_kg,
            "annual_assumption": "3 office days/week × 50 weeks",
        },
        "baseline_kg": round(total_baseline, 2),
        "pooled_kg": round(total_pooled, 2),
        "saved_kg": round(total_saved, 2),
        "cars_removed": int(total_cars),
        "equivalents": {
            "trees_year_daily": round(total_saved / tree_kg, 2),
            "trees_year_annualized": round(annual_saved_kg / tree_kg, 1),
            "petrol_litres": round(total_saved / petrol_kg, 2),
            "annual_saved_kg": round(annual_saved_kg, 1),
        },
        "accepted_only": {
            "pools_accepted": len(accepted_logs),
            "baseline_kg": round(accepted_baseline, 2),
            "pooled_kg": round(accepted_pooled, 2),
            "saved_kg": round(accepted_saved, 2),
            "cars_removed": int(accepted_cars),
        },
        "leaderboard": leaderboard,
        "items": items,
    }


def compute_what_if(
    join_pct: float,
    total_commuters: int,
    avg_solo_km: float,
    avg_occupancy: float = 3.2,
) -> dict[str, Any]:
    """What-if simulator ('if 30% join') for sustainability projection."""
    cfg = get_config()
    car_factor = float(cfg["emissions_kg_per_km"]["car_petrol"])
    tree_kg = float(cfg["equivalents"]["kg_co2_per_tree_year"])
    petrol_kg = float(cfg["equivalents"]["kg_co2_per_litre_petrol"])

    pct = max(0.0, min(100.0, float(join_pct))) / 100.0
    joining = round(total_commuters * pct)
    vehicles_needed = max(1, round(joining / avg_occupancy)) if joining > 0 else 0
    cars_removed = max(0, joining - vehicles_needed)
    baseline_kg = joining * avg_solo_km * car_factor
    pooled_kg = vehicles_needed * (avg_solo_km * 1.18) * car_factor
    saved_kg = max(0.0, baseline_kg - pooled_kg)
    annual_saved_kg = saved_kg * 150

    return {
        "join_pct": round(pct * 100, 1),
        "commuters_joining": joining,
        "cars_removed": cars_removed,
        "daily_baseline_kg": round(baseline_kg, 2),
        "daily_pooled_kg": round(pooled_kg, 2),
        "daily_saved_kg": round(saved_kg, 2),
        "annual_saved_kg": round(annual_saved_kg, 1),
        "annual_trees_equivalent": round(annual_saved_kg / tree_kg, 1),
        "daily_petrol_litres": round(saved_kg / petrol_kg, 2),
        "disclaimer": "Estimated CO2 avoided in our sample dataset (all data fictional).",
    }


def export_esg_csv(impact_data: dict[str, Any]) -> str:
    """Export company ESG leaderboard and summary as CSV string."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["CommuteSync ESG Impact Report (Estimated on Fictional Sample Data)"])
    writer.writerow(["Day", impact_data["day"], "Disclaimer", impact_data["disclaimer"]])
    writer.writerow([])
    writer.writerow(["Company", "Participants", "Baseline_CO2_kg", "Pooled_CO2_kg", "Saved_CO2_kg", "Est_Cars_Removed"])
    for row in impact_data.get("leaderboard", []):
        writer.writerow(
            [
                row["company"],
                row["participants"],
                row["baseline_kg"],
                row["pooled_kg"],
                row["saved_kg"],
                row["cars_removed"],
            ]
        )
    writer.writerow([])
    writer.writerow(
        [
            "TOTAL",
            "",
            impact_data["baseline_kg"],
            impact_data["pooled_kg"],
            impact_data["saved_kg"],
            impact_data["cars_removed"],
        ]
    )
    return buf.getvalue()
