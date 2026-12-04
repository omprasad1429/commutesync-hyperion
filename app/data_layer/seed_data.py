"""Seeded mock datasets (24 scenario commuters, 300-commuter generator, offices, and stops)."""

from __future__ import annotations

import csv
import json
import math
import random
from pathlib import Path
from typing import Any

from faker import Faker

from app.data_layer.config_loader import BASE_DIR, get_config

DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

OFFICES: list[dict[str, Any]] = [
    {
        "id": "ETV",
        "name": "Embassy Tech Village",
        "tech_park": "Embassy Tech Village",
        "corridor": "ORR (Devarabisanahalli)",
        "lat": 12.9358,
        "lon": 77.6950,
    },
    {
        "id": "MNY",
        "name": "Manyata Tech Park",
        "tech_park": "Manyata Tech Park",
        "corridor": "ORR north / Bellary Rd side (Hebbal)",
        "lat": 13.0475,
        "lon": 77.6205,
    },
    {
        "id": "ECP1",
        "name": "Electronic City Phase 1",
        "tech_park": "Electronic City Phase 1",
        "corridor": "Hosur Rd / Electronic City",
        "lat": 12.8456,
        "lon": 77.6603,
    },
    {
        "id": "BGM",
        "name": "Bagmane Tech Park",
        "tech_park": "Bagmane Tech Park",
        "corridor": "CV Raman Nagar / Old Madras Rd",
        "lat": 12.9840,
        "lon": 77.6620,
    },
]

# Section 4.3: Sample fake employees (24) — coordinates are already privacy-offset
SAMPLE_24_EMPLOYEES: list[dict[str, Any]] = [
    {"id": "E001", "name": "Aarav Nair", "company": "Nimbus Labs", "home_area": "Bellandur", "home_lat": 12.9261, "home_lon": 77.6765, "office_id": "ETV", "depart_time": "08:15", "roster": "11100", "vehicle_type": "car", "seats_available": 3, "flex_min": 20, "women_only_pref": False, "gender": "M", "rating": 4.8, "verified": True},
    {"id": "E002", "name": "Divya Rao", "company": "Orbit Systems", "home_area": "Marathahalli", "home_lat": 12.9592, "home_lon": 77.6971, "office_id": "ETV", "depart_time": "08:20", "roster": "11100", "vehicle_type": "none", "seats_available": 0, "flex_min": 20, "women_only_pref": False, "gender": "F", "rating": 4.7, "verified": True},
    {"id": "E003", "name": "Karthik Iyer", "company": "Veda Analytics", "home_area": "Kasavanahalli", "home_lat": 12.9103, "home_lon": 77.6702, "office_id": "ETV", "depart_time": "08:10", "roster": "11110", "vehicle_type": "none", "seats_available": 0, "flex_min": 20, "women_only_pref": False, "gender": "M", "rating": 4.5, "verified": True},
    {"id": "E004", "name": "Meera Shetty", "company": "Kaveri Software", "home_area": "HSR Layout", "home_lat": 12.9118, "home_lon": 77.6476, "office_id": "ETV", "depart_time": "08:25", "roster": "01100", "vehicle_type": "bike", "seats_available": 1, "flex_min": 15, "women_only_pref": True, "gender": "F", "rating": 4.9, "verified": True},
    {"id": "E005", "name": "Rohan Mehta", "company": "Zenith Cloud", "home_area": "Indiranagar", "home_lat": 12.9786, "home_lon": 77.6410, "office_id": "ETV", "depart_time": "08:30", "roster": "10101", "vehicle_type": "none", "seats_available": 0, "flex_min": 20, "women_only_pref": False, "gender": "M", "rating": 4.4, "verified": True},
    {"id": "E006", "name": "Sneha Kulkarni", "company": "Nimbus Labs", "home_area": "Bellandur", "home_lat": 12.9302, "home_lon": 77.6781, "office_id": "ETV", "depart_time": "08:20", "roster": "11100", "vehicle_type": "none", "seats_available": 0, "flex_min": 20, "women_only_pref": False, "gender": "F", "rating": 4.8, "verified": True},
    {"id": "E007", "name": "Imran Sheikh", "company": "Lumen Fintech", "home_area": "Whitefield", "home_lat": 12.9699, "home_lon": 77.7502, "office_id": "ETV", "depart_time": "08:00", "roster": "00111", "vehicle_type": "car", "seats_available": 3, "flex_min": 20, "women_only_pref": False, "gender": "M", "rating": 4.6, "verified": True},
    {"id": "E008", "name": "Priya Menon", "company": "Orbit Systems", "home_area": "Marathahalli", "home_lat": 12.9555, "home_lon": 77.7012, "office_id": "ETV", "depart_time": "08:15", "roster": "11100", "vehicle_type": "none", "seats_available": 0, "flex_min": 20, "women_only_pref": False, "gender": "F", "rating": 4.7, "verified": True},
    {"id": "E009", "name": "Suresh Gowda", "company": "Kaveri Software", "home_area": "Yelahanka", "home_lat": 13.1009, "home_lon": 77.5965, "office_id": "MNY", "depart_time": "08:30", "roster": "11111", "vehicle_type": "car", "seats_available": 3, "flex_min": 20, "women_only_pref": False, "gender": "M", "rating": 4.9, "verified": True},
    {"id": "E010", "name": "Lakshmi Bhat", "company": "Veda Analytics", "home_area": "Yelahanka New Town", "home_lat": 13.0952, "home_lon": 77.5921, "office_id": "MNY", "depart_time": "08:35", "roster": "11101", "vehicle_type": "none", "seats_available": 0, "flex_min": 20, "women_only_pref": False, "gender": "F", "rating": 4.6, "verified": True},
    {"id": "E011", "name": "Vikram Singh", "company": "Zenith Cloud", "home_area": "Hebbal", "home_lat": 13.0360, "home_lon": 77.5972, "office_id": "MNY", "depart_time": "08:40", "roster": "11101", "vehicle_type": "none", "seats_available": 0, "flex_min": 20, "women_only_pref": False, "gender": "M", "rating": 4.5, "verified": True},
    {"id": "E012", "name": "Ananya Reddy", "company": "Nimbus Labs", "home_area": "Kodigehalli", "home_lat": 13.0620, "home_lon": 77.5880, "office_id": "MNY", "depart_time": "08:30", "roster": "01111", "vehicle_type": "none", "seats_available": 0, "flex_min": 20, "women_only_pref": False, "gender": "F", "rating": 4.7, "verified": True},
    {"id": "E013", "name": "Farhan Ali", "company": "Lumen Fintech", "home_area": "Hennur", "home_lat": 13.0392, "home_lon": 77.6368, "office_id": "MNY", "depart_time": "08:50", "roster": "11010", "vehicle_type": "car", "seats_available": 2, "flex_min": 20, "women_only_pref": False, "gender": "M", "rating": 4.4, "verified": True},
    {"id": "E014", "name": "Pooja Hegde", "company": "Orbit Systems", "home_area": "Thanisandra", "home_lat": 13.0560, "home_lon": 77.6330, "office_id": "MNY", "depart_time": "08:55", "roster": "11010", "vehicle_type": "none", "seats_available": 0, "flex_min": 20, "women_only_pref": False, "gender": "F", "rating": 4.5, "verified": False},
    {"id": "E015", "name": "Naveen Kumar", "company": "Kaveri Software", "home_area": "Jakkur", "home_lat": 13.0770, "home_lon": 77.6060, "office_id": "MNY", "depart_time": "08:40", "roster": "11101", "vehicle_type": "none", "seats_available": 0, "flex_min": 20, "women_only_pref": False, "gender": "M", "rating": 4.3, "verified": True},
    {"id": "E016", "name": "Shruthi Pai", "company": "Nimbus Labs", "home_area": "Yelahanka", "home_lat": 13.1030, "home_lon": 77.5940, "office_id": "MNY", "depart_time": "08:25", "roster": "11111", "vehicle_type": "none", "seats_available": 0, "flex_min": 20, "women_only_pref": False, "gender": "F", "rating": 4.8, "verified": True},
    {"id": "E017", "name": "Rahul Desai", "company": "Zenith Cloud", "home_area": "HSR Layout", "home_lat": 12.9101, "home_lon": 77.6439, "office_id": "ECP1", "depart_time": "08:40", "roster": "11110", "vehicle_type": "car", "seats_available": 3, "flex_min": 20, "women_only_pref": False, "gender": "M", "rating": 4.6, "verified": True},
    {"id": "E018", "name": "Neha Joshi", "company": "Veda Analytics", "home_area": "Bommanahalli", "home_lat": 12.9082, "home_lon": 77.6243, "office_id": "ECP1", "depart_time": "08:45", "roster": "11110", "vehicle_type": "none", "seats_available": 0, "flex_min": 20, "women_only_pref": False, "gender": "F", "rating": 4.5, "verified": True},
    {"id": "E019", "name": "Arjun Prabhu", "company": "Lumen Fintech", "home_area": "BTM Layout", "home_lat": 12.9168, "home_lon": 77.6104, "office_id": "ECP1", "depart_time": "08:35", "roster": "11011", "vehicle_type": "none", "seats_available": 0, "flex_min": 20, "women_only_pref": False, "gender": "M", "rating": 4.2, "verified": True},
    {"id": "E020", "name": "Kavya Murthy", "company": "Orbit Systems", "home_area": "Singasandra", "home_lat": 12.8832, "home_lon": 77.6422, "office_id": "ECP1", "depart_time": "08:50", "roster": "11110", "vehicle_type": "none", "seats_available": 0, "flex_min": 20, "women_only_pref": False, "gender": "F", "rating": 4.7, "verified": True},
    {"id": "E021", "name": "Sandeep Rao", "company": "Kaveri Software", "home_area": "Jayanagar", "home_lat": 12.9310, "home_lon": 77.5840, "office_id": "ECP1", "depart_time": "08:30", "roster": "01110", "vehicle_type": "car", "seats_available": 2, "flex_min": 20, "women_only_pref": False, "gender": "M", "rating": 4.5, "verified": True},
    {"id": "E022", "name": "Tanvi Agarwal", "company": "Nimbus Labs", "home_area": "Silk Board", "home_lat": 12.9177, "home_lon": 77.6230, "office_id": "ECP1", "depart_time": "08:45", "roster": "11110", "vehicle_type": "none", "seats_available": 0, "flex_min": 20, "women_only_pref": False, "gender": "F", "rating": 4.8, "verified": True},
    {"id": "E023", "name": "Manoj Kumar", "company": "Zenith Cloud", "home_area": "Begur", "home_lat": 12.8700, "home_lon": 77.6290, "office_id": "ECP1", "depart_time": "08:40", "roster": "11101", "vehicle_type": "bike", "seats_available": 1, "flex_min": 15, "women_only_pref": False, "gender": "M", "rating": 4.3, "verified": True},
    {"id": "E024", "name": "Ishita Banerjee", "company": "Lumen Fintech", "home_area": "Bellandur", "home_lat": 12.9298, "home_lon": 77.6770, "office_id": "ETV", "depart_time": "06:45", "roster": "11100", "vehicle_type": "none", "seats_available": 0, "flex_min": 15, "women_only_pref": False, "gender": "F", "rating": 4.6, "verified": True},
]

POCKETS: dict[str, tuple[float, float, str]] = {
    "Bellandur": (12.9260, 77.6760, "ETV"),
    "Marathahalli": (12.9590, 77.6970, "ETV"),
    "Sarjapur Rd": (12.9100, 77.6700, "ETV"),
    "HSR Layout": (12.9116, 77.6474, "ECP1"),
    "Hebbal": (13.0358, 77.5970, "MNY"),
    "Yelahanka": (13.1007, 77.5963, "MNY"),
    "Hennur": (13.0392, 77.6368, "MNY"),
    "Silk Board": (12.9177, 77.6230, "ECP1"),
    "Singasandra": (12.8832, 77.6422, "ECP1"),
    "Whitefield": (12.9698, 77.7500, "ETV"),
}

COMPANIES: list[str] = [
    "Nimbus Labs",
    "Orbit Systems",
    "Veda Analytics",
    "Kaveri Software",
    "Zenith Cloud",
    "Lumen Fintech",
]

ROSTERS: list[str] = ["11100", "01110", "10101", "11111", "01011", "00111"]

# Pre-seeded metro & bus stops for first/last mile (Overpass fallback per Section 3.3 & 5.1)
DEFAULT_STOPS: list[dict[str, Any]] = [
    {"id": "S01", "name": "Silk Board Metro / Hub", "type": "metro", "line": "ORR-Blue", "lat": 12.9177, "lon": 77.6238},
    {"id": "S02", "name": "HSR Layout (Agara) Stop", "type": "metro", "line": "ORR-Blue", "lat": 12.9209, "lon": 77.6478},
    {"id": "S03", "name": "Iblur Junction", "type": "bus", "line": "ORR-Blue", "lat": 12.9212, "lon": 77.6644},
    {"id": "S04", "name": "Bellandur Gate Metro", "type": "metro", "line": "ORR-Blue", "lat": 12.9278, "lon": 77.6762},
    {"id": "S05", "name": "Ecospace / ETV Gate", "type": "metro", "line": "ORR-Blue", "lat": 12.9310, "lon": 77.6845},
    {"id": "S06", "name": "Kadubeesanahalli Metro", "type": "metro", "line": "ORR-Blue", "lat": 12.9412, "lon": 77.6978},
    {"id": "S07", "name": "Marathahalli Bridge Hub", "type": "metro", "line": "ORR-Blue", "lat": 12.9569, "lon": 77.7011},
    {"id": "S08", "name": "KR Puram Metro", "type": "metro", "line": "ORR-Blue", "lat": 13.0002, "lon": 77.6789},
    {"id": "S09", "name": "Nagawara / Manyata South", "type": "metro", "line": "ORR-Blue", "lat": 13.0428, "lon": 77.6194},
    {"id": "S10", "name": "Hebbal Flyover Hub", "type": "metro", "line": "ORR-Blue", "lat": 13.0358, "lon": 77.5970},
    {"id": "S11", "name": "Yelahanka Old Town Bus", "type": "bus", "line": "Bellary-North", "lat": 13.1005, "lon": 77.5960},
    {"id": "S12", "name": "Kodigehalli Gate Stop", "type": "bus", "line": "Bellary-North", "lat": 13.0630, "lon": 77.5920},
    {"id": "S13", "name": "Manyata Main Gate Bus", "type": "bus", "line": "Bellary-North", "lat": 13.0462, "lon": 77.6196},
    {"id": "S14", "name": "BTM Layout Jayadeva Metro", "type": "metro", "line": "Yellow-Hosur", "lat": 12.9165, "lon": 77.6012},
    {"id": "S15", "name": "Bommanahalli Metro", "type": "metro", "line": "Yellow-Hosur", "lat": 12.9041, "lon": 77.6248},
    {"id": "S16", "name": "Singasandra Metro", "type": "metro", "line": "Yellow-Hosur", "lat": 12.8819, "lon": 77.6442},
    {"id": "S17", "name": "Electronic City Metro", "type": "metro", "line": "Yellow-Hosur", "lat": 12.8452, "lon": 77.6616},
    {"id": "S18", "name": "Indiranagar Metro", "type": "metro", "line": "Purple-Line", "lat": 12.9784, "lon": 77.6408},
    {"id": "S19", "name": "Baiyappanahalli / BGM Metro", "type": "metro", "line": "Purple-Line", "lat": 12.9907, "lon": 77.6525},
    {"id": "S20", "name": "Whitefield Kadugodi Metro", "type": "metro", "line": "Purple-Line", "lat": 12.9958, "lon": 77.7592},
]


def _make_work_email(name: str, company: str) -> str:
    slug = "".join(ch for ch in name.lower() if ch.isalnum() or ch == " ").strip().replace(" ", ".")
    domain = "".join(ch for ch in company.lower() if ch.isalnum()) + ".example"
    return f"{slug}@{domain}"


def offset_coordinate(lat: float, lon: float, offset_m: float = 250.0, seed: int | None = None) -> tuple[float, float]:
    """Offset a lat/lon point by ~offset_m metres for home location privacy."""
    rng = random.Random(seed) if seed is not None else random
    angle = rng.uniform(0, 2 * math.pi)
    d_lat = (offset_m * math.cos(angle)) / 111_320.0
    d_lon = (offset_m * math.sin(angle)) / (111_320.0 * math.cos(math.radians(lat)))
    return round(lat + d_lat, 4), round(lon + d_lon, 4)


def _normalize_sample_row(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "company": row["company"],
        "work_email": _make_work_email(row["name"], row["company"]),
        "home_area": row["home_area"],
        "home_lat": float(row["home_lat"]),
        "home_lon": float(row["home_lon"]),
        "office_id": row["office_id"],
        "vehicle_type": row["vehicle_type"],
        "seats_available": int(row["seats_available"]),
        "depart_time": row["depart_time"],
        "flex_min": int(row["flex_min"]),
        "roster": row["roster"],
        "women_only_pref": bool(row["women_only_pref"]),
        "gender": row.get("gender", "F" if row["women_only_pref"] else "M"),
        "rating": float(row["rating"]),
        "verified": bool(row["verified"]),
    }


def generate_mock_commuters(total: int = 300, include_sample_24: bool = True, seed: int = 42) -> list[dict[str, Any]]:
    """Generate seeded fake commuters per Section 4.5, preserving E001-E024 scenario rows when requested."""
    rng = random.Random(seed)
    fake = Faker("en_IN")
    fake.seed_instance(seed)

    rows: list[dict[str, Any]] = []
    start_idx = 1
    if include_sample_24:
        for s in SAMPLE_24_EMPLOYEES:
            rows.append(_normalize_sample_row(s))
        start_idx = len(SAMPLE_24_EMPLOYEES) + 1

    pocket_items = list(POCKETS.items())
    for i in range(start_idx, total + 1):
        area, (lat, lon, office) = rng.choice(pocket_items)
        has_car = rng.random() < 0.45
        has_bike = (not has_car) and (rng.random() < 0.12)
        vehicle_type = "car" if has_car else ("bike" if has_bike else "none")
        seats = rng.choice([2, 3]) if has_car else (1 if has_bike else 0)
        is_female = rng.random() < 0.42
        name = fake.name_female() if is_female else fake.name_male()
        company = rng.choice(COMPANIES)
        women_only = is_female and (rng.random() < 0.25)

        rows.append(
            {
                "id": f"E{i:03d}",
                "name": name,
                "company": company,
                "work_email": _make_work_email(name, company),
                "home_area": area,
                "home_lat": round(lat + rng.gauss(0, 0.008), 4),
                "home_lon": round(lon + rng.gauss(0, 0.008), 4),
                "office_id": office,
                "vehicle_type": vehicle_type,
                "seats_available": seats,
                "depart_time": f"08:{rng.randrange(0, 60, 5):02d}",
                "flex_min": rng.choice([15, 20, 30]),
                "roster": rng.choice(ROSTERS),
                "women_only_pref": women_only,
                "gender": "F" if is_female else "M",
                "rating": round(rng.uniform(3.6, 5.0), 1),
                "verified": rng.random() < 0.85,
            }
        )
    return rows


def ensure_seed_files() -> tuple[Path, Path, Path]:
    """Write sample_24_commuters.csv, mock_commuters.csv, and stops.json if missing."""
    sample_csv = DATA_DIR / "sample_24_commuters.csv"
    mock_csv = DATA_DIR / "mock_commuters.csv"
    stops_json = DATA_DIR / "stops.json"

    sample_rows = [_normalize_sample_row(r) for r in SAMPLE_24_EMPLOYEES]
    with open(sample_csv, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(sample_rows[0].keys()))
        writer.writeheader()
        writer.writerows(sample_rows)

    full_rows = generate_mock_commuters(total=300, include_sample_24=True, seed=42)
    with open(mock_csv, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(full_rows[0].keys()))
        writer.writeheader()
        writer.writerows(full_rows)

    if not stops_json.exists():
        with open(stops_json, "w", encoding="utf-8") as fh:
            json.dump(DEFAULT_STOPS, fh, indent=2)

    return sample_csv, mock_csv, stops_json


def load_stops() -> list[dict[str, Any]]:
    """Load metro and bus stops from data/stops.json."""
    stops_json = DATA_DIR / "stops.json"
    if not stops_json.exists():
        ensure_seed_files()
    with open(stops_json, "r", encoding="utf-8") as fh:
        return json.load(fh)
