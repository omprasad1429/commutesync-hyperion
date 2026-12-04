"""FastAPI application entrypoint for CommuteSync (Hyperion 2026 | PS 3.1)."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router as api_router
from app.data_layer.database import CommuterModel, SessionLocal, init_db, seed_database


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        if db.query(CommuterModel).count() == 0:
            seed_database(db, dataset="300")
    finally:
        db.close()
    yield


app = FastAPI(
    title="CommuteSync API",
    description="Hyper-Local Tech Park Commute and Micro-Mobility Optimizer (Hyperion 2026 | PS 3.1)",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "CommuteSync"}
