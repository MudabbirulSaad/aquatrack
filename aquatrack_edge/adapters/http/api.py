from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from threading import Lock

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from aquatrack_edge.application.use_cases.dashboard import DashboardUseCases
from aquatrack_edge.config.settings import load_settings
from aquatrack_edge.domain.models import DashboardSettings
from aquatrack_edge.infrastructure.composition.applications import build_dashboard_application
from aquatrack_edge.infrastructure.composition.db import build_persistence


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    persistence = build_persistence(load_settings().database, owner="http-api")
    app.state.persistence = persistence
    app.state.dashboard = build_dashboard_application(persistence)
    app.state.dashboard_lock = Lock()
    try:
        yield
    finally:
        app.state.persistence.close()


app = FastAPI(title="AquaTrack Edge API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["*"],
)


class DashboardSettingsPayload(BaseModel):
    temp_min: float
    temp_max: float
    chart_min: float
    chart_max: float
    water_threshold: int
    manual_mode: bool
    manual_led: bool
    manual_buzzer: bool
    dht_status: bool
    water_status: bool

    def to_domain(self) -> DashboardSettings:
        return DashboardSettings(**self.model_dump())


def get_shared_dashboard_application(request: Request) -> Iterator[DashboardUseCases]:
    with request.app.state.dashboard_lock:
        request.app.state.persistence.ensure_connected()
        yield request.app.state.dashboard


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/dashboard")
def get_dashboard(dashboard: DashboardUseCases = Depends(get_shared_dashboard_application)) -> dict:
    try:
        return dashboard.get_snapshot().to_dict()
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database service unavailable") from exc


@app.patch("/api/settings")
def update_settings(
    payload: DashboardSettingsPayload,
    dashboard: DashboardUseCases = Depends(get_shared_dashboard_application),
) -> dict[str, bool]:
    try:
        dashboard.update_settings(payload.to_domain())
        return {"success": True}
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Failed to update system configuration") from exc
