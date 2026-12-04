"""SQLAlchemy + SQLite persistence layer matching Section 4.1 schema."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import Boolean, Column, Float, ForeignKey, Integer, String, Text, UniqueConstraint, create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from app.data_layer.config_loader import BASE_DIR
from app.data_layer.seed_data import OFFICES, ensure_seed_files, generate_mock_commuters

DB_PATH = Path(os.getenv("COMMUTESYNC_DB_PATH", str(BASE_DIR / "data" / "commutesync.db")))
if not DB_PATH.is_absolute():
    DB_PATH = BASE_DIR / DB_PATH
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]


class OfficeModel(Base):
    __tablename__ = "offices"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    tech_park = Column(String, nullable=False)
    corridor = Column(String, nullable=False)
    lat = Column(Float, nullable=False)
    lon = Column(Float, nullable=False)


class CommuterModel(Base):
    __tablename__ = "commuters"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    company = Column(String, nullable=False)
    work_email = Column(String, nullable=False)
    home_area = Column(String, nullable=False)
    home_lat = Column(Float, nullable=False)
    home_lon = Column(Float, nullable=False)
    office_id = Column(String, ForeignKey("offices.id"), nullable=False)
    vehicle_type = Column(String, nullable=False)
    seats_available = Column(Integer, nullable=False)
    depart_time = Column(String, nullable=False)
    flex_min = Column(Integer, nullable=False)
    women_only_pref = Column(Boolean, default=False)
    gender = Column(String, default="M")
    rating = Column(Float, default=4.5)
    verified = Column(Boolean, default=True)


class RosterModel(Base):
    __tablename__ = "rosters"

    commuter_id = Column(String, ForeignKey("commuters.id"), primary_key=True)
    mon = Column(Integer, nullable=False, default=1)
    tue = Column(Integer, nullable=False, default=1)
    wed = Column(Integer, nullable=False, default=1)
    thu = Column(Integer, nullable=False, default=1)
    fri = Column(Integer, nullable=False, default=1)


class RouteModel(Base):
    __tablename__ = "routes"

    commuter_id = Column(String, ForeignKey("commuters.id"), primary_key=True)
    geojson = Column(Text, nullable=False)
    distance_km = Column(Float, nullable=False)
    duration_min = Column(Float, nullable=False)
    source = Column(String, nullable=False, default="cache")


class PoolModel(Base):
    __tablename__ = "pools"

    id = Column(String, primary_key=True)
    day = Column(String, primary_key=True)
    mode = Column(String, nullable=False)  # car | bike | shuttle
    driver_id = Column(String, nullable=True)
    member_ids = Column(Text, nullable=False)  # JSON list
    pickup_order = Column(Text, nullable=False)  # JSON list
    total_km = Column(Float, nullable=False)
    detour_min = Column(Float, nullable=False, default=0.0)
    score = Column(Float, nullable=False, default=0.0)
    status = Column(String, nullable=False, default="suggested")  # suggested | requested | accepted | declined
    shared_days = Column(Integer, nullable=False, default=1)
    core_days = Column(Text, nullable=False, default="[]")
    route_geojson = Column(Text, nullable=True)


class ImpactLogModel(Base):
    __tablename__ = "impact_log"
    __table_args__ = (UniqueConstraint("pool_id", "day", name="uq_impact_pool_day"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    pool_id = Column(String, nullable=False)
    day = Column(String, nullable=False)
    baseline_kg = Column(Float, nullable=False)
    pooled_kg = Column(Float, nullable=False)
    saved_kg = Column(Float, nullable=False)
    cars_removed = Column(Integer, nullable=False)
    recorded_at = Column(String, nullable=False)


def init_db() -> None:
    """Create database tables if they do not exist."""
    Base.metadata.create_all(bind=engine)


def get_db():
    """FastAPI dependency yielding a SQLAlchemy session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def seed_database(db: Session, dataset: str = "300") -> dict[str, Any]:
    """Clear and re-seed offices, commuters, rosters, and impact logs."""
    ensure_seed_files()

    db.query(ImpactLogModel).delete()
    db.query(PoolModel).delete()
    db.query(RouteModel).delete()
    db.query(RosterModel).delete()
    db.query(CommuterModel).delete()
    db.query(OfficeModel).delete()
    db.commit()

    for off in OFFICES:
        db.add(OfficeModel(**off))

    total = 24 if dataset == "sample24" else 300
    rows = generate_mock_commuters(total=total, include_sample_24=True, seed=42)

    for r in rows:
        db.add(
            CommuterModel(
                id=r["id"],
                name=r["name"],
                company=r["company"],
                work_email=r["work_email"],
                home_area=r["home_area"],
                home_lat=r["home_lat"],
                home_lon=r["home_lon"],
                office_id=r["office_id"],
                vehicle_type=r["vehicle_type"],
                seats_available=r["seats_available"],
                depart_time=r["depart_time"],
                flex_min=r["flex_min"],
                women_only_pref=r["women_only_pref"],
                gender=r["gender"],
                rating=r["rating"],
                verified=r["verified"],
            )
        )
        roster_str = r["roster"]
        db.add(
            RosterModel(
                commuter_id=r["id"],
                mon=int(roster_str[0]),
                tue=int(roster_str[1]),
                wed=int(roster_str[2]),
                thu=int(roster_str[3]),
                fri=int(roster_str[4]),
            )
        )

    db.commit()
    return {
        "dataset": dataset,
        "commuters_seeded": len(rows),
        "offices_seeded": len(OFFICES),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
