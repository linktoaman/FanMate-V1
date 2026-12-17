"""Expose the FanMate preview API."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, FastAPI, HTTPException, Request, status
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from api.config import ApiSettings
from api.scenario import SCENARIO_PATH, Scenario, load_scenario

router = APIRouter()


class HealthResponse(BaseModel):
    """Represent a running preview API."""

    status: Literal["ok"]


class ScenarioUnavailableResponse(BaseModel):
    """Describe the public error when no scenario can be served."""

    detail: Literal["Scenario unavailable"]


@router.get(
    "/api/v1/scenario",
    response_model=Scenario,
    status_code=status.HTTP_200_OK,
    responses={503: {"model": ScenarioUnavailableResponse}},
    summary="Read the public Northbank scenario",
    tags=["scenario"],
)
async def get_scenario(request: Request) -> Scenario:
    """Return the validated snapshot, never the raw fixture."""
    scenario: Scenario | None = getattr(request.app.state, "scenario", None)
    if scenario is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Scenario unavailable",
        )
    return scenario


@router.get(
    "/api/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Check preview API health",
    tags=["health"],
)
async def health() -> HealthResponse:
    """Report API health without loading packaged application files."""
    return HealthResponse(status="ok")


def create_app(*, scenario_path: Path = SCENARIO_PATH) -> FastAPI:
    """Create an API that loads its scenario from the supplied path."""

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        application.state.scenario = await run_in_threadpool(
            load_scenario, scenario_path,
        )
        yield

    settings = ApiSettings()
    application = FastAPI(
        title="FanMate",
        lifespan=lifespan,
        docs_url="/docs" if settings.docs_enabled else None,
        redoc_url="/redoc" if settings.docs_enabled else None,
        openapi_url="/openapi.json" if settings.docs_enabled else None,
    )
    application.include_router(router)
    return application


app = create_app()
