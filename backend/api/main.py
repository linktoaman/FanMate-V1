"""Serve FanMate's public API and packaged frontend."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from html.parser import HTMLParser
from pathlib import Path
from typing import Literal
from urllib.parse import unquote, urlsplit

from fastapi import (
    APIRouter,
    FastAPI,
    HTTPException,
    Request,
    Response,
    status,
)
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, TypeAdapter
from starlette.concurrency import run_in_threadpool
from starlette.convertors import PathConvertor, register_url_convertor

from api.config import ApiSettings
from api.scenario import SCENARIO_PATH, Scenario, load_scenario

BUILD_PATH = Path(__file__).resolve().parents[2] / "frontend" / "dist"
_ASSET_LINKS = {"stylesheet", "modulepreload", "preload", "icon", "manifest"}
_RESERVED_PREFIXES = ("api", "health")
_MANIFEST_PATH = ".vite/manifest.json"
router = APIRouter()


class _FrontendPathConvertor(PathConvertor):
    regex = rf"(?!(?:{'|'.join(_RESERVED_PREFIXES)})(?:/|$)).*"


register_url_convertor("fanmate_frontend", _FrontendPathConvertor())


class _BuildChunk(BaseModel):
    file: str
    css: list[str] = Field(default_factory=list)
    assets: list[str] = Field(default_factory=list)


_BUILD_MANIFEST = TypeAdapter(dict[str, _BuildChunk])


class _EntryAssets(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.paths: set[str] = set()
        self.scripts: set[str] = set()

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]],
    ) -> None:
        """Collect same-origin scripts and asset links from the build."""
        attributes = dict(attrs)
        if tag == "script":
            reference = attributes.get("src")
        elif tag == "link" and _ASSET_LINKS.intersection(
            (attributes.get("rel") or "").lower().split(),
        ):
            reference = attributes.get("href")
        else:
            return

        if reference:
            url = urlsplit(reference)
            if not url.scheme and not url.netloc and url.path:
                path = unquote(url.path).lstrip("/")
                self.paths.add(path)
                if tag == "script":
                    self.scripts.add(path)


def _build_file(build_path: Path, resource_path: str) -> Path | None:
    if resource_path.partition("/")[0] in _RESERVED_PREFIXES:
        return None
    try:
        file_path = (build_path / resource_path).resolve()
        if file_path.is_relative_to(build_path) and file_path.is_file():
            return file_path
    except (OSError, RuntimeError, ValueError):
        return None
    return None


def _build_is_ready(build_path: Path) -> bool:
    entry = _build_file(build_path, "index.html")
    manifest = _build_file(build_path, _MANIFEST_PATH)
    if entry is None or manifest is None:
        return False

    assets = _EntryAssets()
    try:
        assets.feed(entry.read_text(encoding="utf-8"))
        assets.close()
        chunks = _BUILD_MANIFEST.validate_json(manifest.read_bytes())
        entry_chunk = chunks.get("index.html")
        if entry_chunk is None or entry_chunk.file not in assets.scripts:
            return False
        for chunk in chunks.values():
            assets.paths.update((chunk.file, *chunk.css, *chunk.assets))
        for resource_path in assets.paths:
            asset = _build_file(build_path, resource_path)
            if asset is None:
                return False
            with asset.open("rb") as asset_stream:
                if not asset_stream.read(1):
                    return False
    except (OSError, ValueError):
        return False
    return True


class HealthResponse(BaseModel):
    """Represent a running preview API."""

    status: Literal["ok"]


class ReadinessResponse(BaseModel):
    """Represent public deployment readiness without diagnostics."""

    status: Literal["ready", "unavailable"]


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


@router.get(
    "/health/ready",
    response_model=ReadinessResponse,
    responses={503: {"model": ReadinessResponse}},
    summary="Check deployment readiness",
    tags=["health"],
)
def readiness(request: Request, response: Response) -> ReadinessResponse:
    """Check the validated snapshot and the packaged frontend files."""
    response.headers["Cache-Control"] = "no-store"
    if (
        getattr(request.app.state, "scenario", None) is not None
        and _build_is_ready(request.app.state.build_path)
    ):
        return ReadinessResponse(status="ready")
    response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return ReadinessResponse(status="unavailable")


@router.get("/{resource_path:fanmate_frontend}", include_in_schema=False)
def frontend_file(request: Request, resource_path: str) -> FileResponse:
    """Serve only actual frontend build files, not an HTML fallback."""
    file_path = _build_file(
        request.app.state.build_path, resource_path or "index.html",
    )
    if file_path is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return FileResponse(file_path)


def create_app(
    *, scenario_path: Path = SCENARIO_PATH, build_path: Path = BUILD_PATH,
) -> FastAPI:
    """Create the API with its scenario and optional frontend build."""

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
    application.state.build_path = build_path.resolve()
    application.include_router(router)
    return application


app = create_app()
