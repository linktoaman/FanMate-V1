"""Exercise the public scenario contract in-process."""

import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from api.main import create_app
from api.scenario import SCENARIO_PATH

pytestmark = pytest.mark.anyio
SCENARIO_ROUTE = "/api/v1/scenario"
READY_ROUTE = "/health/ready"
PREVIEW_HEALTH_ROUTE = "/api/health"


@pytest.fixture
def anyio_backend() -> str:
    """Run the API lifespan on its asyncio runtime."""
    return "asyncio"


@asynccontextmanager
async def _scenario_client(
    fixture: Path, build_path: Path,
) -> AsyncIterator[AsyncClient]:
    app = create_app(scenario_path=fixture, build_path=build_path)
    async with (
        app.router.lifespan_context(app),
        AsyncClient(
            transport=ASGITransport(app=app), base_url="http://fanmate.test",
        ) as client,
    ):
        yield client


def _check_equal(actual: object, expected: object) -> None:
    if actual != expected:
        pytest.fail(f"Expected {expected!r}, got {actual!r}")


async def _check_preview_health(client: AsyncClient) -> None:
    response = await client.get(PREVIEW_HEALTH_ROUTE)
    _check_equal(response.status_code, 200)
    _check_equal(response.json(), {"status": "ok"})


async def _check_readiness(
    client: AsyncClient, status_code: int, readiness_status: str,
) -> None:
    response = await client.get(READY_ROUTE)
    _check_equal(response.status_code, status_code)
    _check_equal(response.json(), {"status": readiness_status})
    _check_equal(response.headers["cache-control"], "no-store")


async def test_serves_validated_version_one_snapshot(tmp_path: Path) -> None:
    """Verify the v1 wire payload is served from the startup snapshot.

    c6978d161be74106bf74812004ae28fe / TASK-002 / AC-002.
    c6978d161be74106bf74812004ae28fe / TASK-004 / AC-004.
    """
    raw_fixture = SCENARIO_PATH.read_bytes()
    fixture = tmp_path / SCENARIO_PATH.name
    fixture.write_bytes(raw_fixture)
    async with _scenario_client(fixture, fixture.parent / "dist") as client:
        fixture.unlink()
        response = await client.get(SCENARIO_ROUTE)

    _check_equal(response.status_code, 200)
    _check_equal(response.headers["content-type"], "application/json")
    data = response.json()
    _check_equal(data, json.loads(raw_fixture))
    _check_equal(data["contractVersion"], 1)
    _check_equal(data["event"]["id"], "event-northbank")
    seats = data["seats"]
    _check_equal(seats["swapCandidateSeatId"], seats["other"]["id"])
    lost = data["lost"]
    _check_equal(lost["candidate"]["reportId"], lost["report"]["id"])
    _check_equal(lost["pickup"]["candidateId"], lost["candidate"]["id"])


async def _assert_unavailable(fixture: Path) -> None:
    async with _scenario_client(fixture, fixture.parent / "dist") as client:
        response = await client.get(SCENARIO_ROUTE)
    _check_equal(response.status_code, 503)
    _check_equal(response.json(), {"detail": "Scenario unavailable"})


@pytest.mark.parametrize(
    "contents",
    (None, b"invalid JSON fixture diagnostics"),
    ids=("missing", "malformed"),
)
async def test_missing_or_malformed_fixture_is_unavailable(
    tmp_path: Path, contents: bytes | None,
) -> None:
    """Verify missing and malformed fixtures yield sanitized 503s.

    c6978d161be74106bf74812004ae28fe / TASK-002 / AC-002.
    c6978d161be74106bf74812004ae28fe / TASK-004 / AC-004.
    """
    fixture = tmp_path / SCENARIO_PATH.name
    if contents is not None:
        fixture.write_bytes(contents)
    await _assert_unavailable(fixture)


@pytest.mark.parametrize(
    ("keys", "value"),
    (
        (("contractVersion",), 2),
        (("contractVersion",), True),
        (("contractVersion",), 1.0),
        (("revision",), "  "),
        (("event", "dateLabel"), None),
        (("group", "members"), []),
        (("group", "landmarks"), []),
        (("group", "landmarks", 1, "id"), "north-gate-mural"),
        (("seats", "group", "id"), "seat-other"),
        (("seats", "group", "seat"), "9"),
        (("seats", "swapCandidateSeatId"), "seat-attendee"),
        (("lost", "candidate", "reportId"), "wrong-report"),
        (("lost", "pickup", "candidateId"), "wrong-candidate"),
        (("lost", "verificationDetails"), []),
        (("lost", "verificationDetails", 1, "id"), "stripes"),
        (("lost", "verificationDetails", 1, "label"), "white stripes"),
    ),
)
async def test_invalid_fixture_is_unavailable(
    tmp_path: Path, keys: tuple[str | int, ...], value: object,
) -> None:
    """Verify schema and reference violations yield sanitized 503s.

    c6978d161be74106bf74812004ae28fe / TASK-002 / AC-002.
    c6978d161be74106bf74812004ae28fe / TASK-004 / AC-004.
    """
    data = json.loads(SCENARIO_PATH.read_bytes())
    record = data
    for key in keys[:-1]:
        record = record[key]
    if value is None:
        del record[keys[-1]]
    else:
        record[keys[-1]] = value

    fixture = tmp_path / SCENARIO_PATH.name
    fixture.write_text(json.dumps(data), encoding="utf-8")
    await _assert_unavailable(fixture)


@pytest.fixture
def packaged_build(tmp_path: Path) -> Path:
    """Create a minimal Vite-like build independent of npm."""
    build = tmp_path / "dist"
    (build / "assets").mkdir(parents=True)
    (build / ".vite").mkdir()
    (build / "index.html").write_text(
        '<script type="module" src="/assets/app.js"></script>'
        '<link rel="stylesheet" href="./assets/app.css">',
        encoding="utf-8",
    )
    (build / "assets/app.js").write_text(
        'import "./startup.js";', encoding="utf-8",
    )
    (build / "assets/startup.js").write_text("export {};", encoding="utf-8")
    (build / "assets/app.css").write_text("body {}", encoding="utf-8")
    (build / ".vite/manifest.json").write_text(
        json.dumps({
            "index.html": {
                "file": "assets/app.js",
                "imports": ["_startup.js"],
                "css": ["assets/app.css"],
            },
            "_startup.js": {"file": "assets/startup.js"},
        }),
        encoding="utf-8",
    )
    return build


async def test_serves_packaged_entry_and_assets(packaged_build: Path) -> None:
    """Verify a ready package serves static files and the scenario API.

    c6978d161be74106bf74812004ae28fe / TASK-003 / AC-003.
    c6978d161be74106bf74812004ae28fe / TASK-004 / AC-004.
    """
    for namespace in ("api", "health"):
        (packaged_build / namespace).mkdir()
        (packaged_build / namespace / "missing").write_text(
            "not public", encoding="utf-8",
        )

    async with _scenario_client(SCENARIO_PATH, packaged_build) as client:
        for path, file_name in (
            ("/", "index.html"),
            ("/assets/app.js", "assets/app.js"),
            ("/assets/app.css", "assets/app.css"),
        ):
            response = await client.get(path)
            _check_equal(response.status_code, 200)
            expected = (packaged_build / file_name).read_bytes()
            _check_equal(response.content, expected)
        for path in ("/missing", "/api/missing", "/health/missing"):
            response = await client.get(path)
            _check_equal(response.status_code, 404)
            _check_equal(response.json(), {"detail": "Not Found"})
        for path in (PREVIEW_HEALTH_ROUTE, READY_ROUTE):
            response = await client.get(f"{path}/")
            _check_equal(response.status_code, 307)
            _check_equal(
                response.headers["location"], f"http://fanmate.test{path}",
            )
            _check_equal((await client.post(path)).status_code, 405)
        for path in ("/api/missing", "/health/missing"):
            _check_equal((await client.post(path)).status_code, 404)
        scenario = await client.get(SCENARIO_ROUTE)
        _check_equal(scenario.status_code, 200)
        _check_equal(scenario.json(), json.loads(SCENARIO_PATH.read_bytes()))
        await _check_readiness(client, 200, "ready")
        await _check_preview_health(client)


async def test_scenario_exposure_is_read_only(packaged_build: Path) -> None:
    """Verify public reads set no cookie and reject mutation methods.

    c6978d161be74106bf74812004ae28fe / TASK-004 / AC-004.
    """
    async with _scenario_client(SCENARIO_PATH, packaged_build) as client:
        scenario = await client.get(SCENARIO_ROUTE)
        _check_equal(scenario.status_code, 200)
        _check_equal(scenario.headers.get("set-cookie"), None)
        for method in ("POST", "PUT", "PATCH", "DELETE"):
            response = await client.request(method, SCENARIO_ROUTE)
            _check_equal(response.status_code, 405)
            _check_equal(response.headers["allow"], "GET")
        repeated_read = await client.get(SCENARIO_ROUTE)
        _check_equal(repeated_read.json(), scenario.json())
        for path in (
            f"/fixtures/{SCENARIO_PATH.name}",
            f"/backend/fixtures/{SCENARIO_PATH.name}",
        ):
            response = await client.get(path)
            _check_equal(response.status_code, 404)
            _check_equal(response.json(), {"detail": "Not Found"})


@pytest.mark.parametrize(
    "missing",
    (
        "index.html",
        "assets/app.js",
        "assets/app.css",
        "assets/startup.js",
        ".vite/manifest.json",
    ),
)
async def test_missing_build_file_is_not_ready(
    packaged_build: Path, missing: str,
) -> None:
    """Verify build failures do not affect scenario or preview health.

    c6978d161be74106bf74812004ae28fe / TASK-003 / AC-003.
    c6978d161be74106bf74812004ae28fe / TASK-004 / AC-004.
    """
    async with _scenario_client(SCENARIO_PATH, packaged_build) as client:
        await _check_readiness(client, 200, "ready")
        (packaged_build / missing).unlink()
        await _check_readiness(client, 503, "unavailable")
        missing_route = "/" if missing == "index.html" else f"/{missing}"
        _check_equal((await client.get(missing_route)).status_code, 404)
        if missing != "index.html":
            _check_equal((await client.get("/")).status_code, 200)
        _check_equal((await client.get(SCENARIO_ROUTE)).status_code, 200)
        await _check_preview_health(client)


@pytest.mark.parametrize("contents", (None, '{"contractVersion": 2}'))
async def test_missing_or_invalid_scenario_is_not_ready(
    packaged_build: Path, tmp_path: Path, contents: str | None,
) -> None:
    """Verify scenario failures block readiness even with a working build.

    c6978d161be74106bf74812004ae28fe / TASK-003 / AC-003.
    c6978d161be74106bf74812004ae28fe / TASK-004 / AC-004.
    """
    fixture = tmp_path / SCENARIO_PATH.name
    if contents is not None:
        fixture.write_text(contents, encoding="utf-8")

    async with _scenario_client(fixture, packaged_build) as client:
        await _check_readiness(client, 503, "unavailable")
        scenario = await client.get(SCENARIO_ROUTE)
        _check_equal(scenario.status_code, 503)
        _check_equal(scenario.json(), {"detail": "Scenario unavailable"})
        _check_equal((await client.get("/")).status_code, 200)
        await _check_preview_health(client)
