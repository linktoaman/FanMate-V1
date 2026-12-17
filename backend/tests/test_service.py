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


@pytest.fixture
def anyio_backend() -> str:
    """Run the API lifespan on its asyncio runtime."""
    return "asyncio"


@asynccontextmanager
async def _scenario_client(fixture: Path) -> AsyncIterator[AsyncClient]:
    app = create_app(scenario_path=fixture)
    async with (
        app.router.lifespan_context(app),
        AsyncClient(
            transport=ASGITransport(app=app), base_url="http://fanmate.test",
        ) as client,
    ):
        yield client


async def test_serves_validated_version_one_snapshot(tmp_path: Path) -> None:
    """Verify the v1 wire payload is served from the startup snapshot.

    c6978d161be74106bf74812004ae28fe / TASK-002 / AC-002.
    """
    raw_fixture = SCENARIO_PATH.read_bytes()
    fixture = tmp_path / SCENARIO_PATH.name
    fixture.write_bytes(raw_fixture)
    async with _scenario_client(fixture) as client:
        fixture.unlink()
        response = await client.get(SCENARIO_ROUTE)

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    data = response.json()
    assert data == json.loads(raw_fixture)
    assert data["contractVersion"] == 1
    assert data["event"]["id"] == "event-northbank"
    seats = data["seats"]
    assert seats["swapCandidateSeatId"] == seats["other"]["id"]
    lost = data["lost"]
    assert lost["candidate"]["reportId"] == lost["report"]["id"]
    assert lost["pickup"]["candidateId"] == lost["candidate"]["id"]


async def _assert_unavailable(fixture: Path) -> None:
    async with _scenario_client(fixture) as client:
        response = await client.get(SCENARIO_ROUTE)
    assert response.status_code == 503
    assert response.json() == {"detail": "Scenario unavailable"}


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
