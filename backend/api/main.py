"""Expose the FanMate preview API."""

from typing import Literal

from fastapi import FastAPI, status
from pydantic import BaseModel

from api.config import ApiSettings

settings = ApiSettings()
app = FastAPI(
    title="FanMate",
    docs_url="/docs" if settings.docs_enabled else None,
    redoc_url="/redoc" if settings.docs_enabled else None,
    openapi_url="/openapi.json" if settings.docs_enabled else None,
)


class HealthResponse(BaseModel):
    """Represent a running preview API."""

    status: Literal["ok"]


@app.get(
    "/api/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Check preview API health",
    tags=["health"],
)
async def health() -> HealthResponse:
    """Report API health without loading packaged application files."""
    return HealthResponse(status="ok")
