import uuid

from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import Event, Problem, Run


async def _create(client: AsyncClient, problem: str = "Design a rate limiter") -> dict:
    resp = await client.post("/api/runs", json={"problem": problem, "title": "RL"})
    assert resp.status_code == 201
    return resp.json()


async def test_create_run(
    client: AsyncClient, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    body = await _create(client)
    assert body["status"] == "CREATED"
    run_id = uuid.UUID(body["run_id"])

    async with session_factory() as s:
        run = await s.scalar(select(Run).where(Run.id == run_id))
        assert run is not None
        assert run.config_snapshot["max_rounds"] == run.max_rounds
        assert await s.scalar(select(func.count()).select_from(Problem)) == 1
        events = (await s.scalars(select(Event).where(Event.run_id == run_id))).all()
        assert [e.type for e in events] == ["RUN_CREATED"]


async def test_create_run_validation(client: AsyncClient) -> None:
    resp = await client.post("/api/runs", json={"problem": ""})
    assert resp.status_code == 422


async def test_get_run(client: AsyncClient) -> None:
    run_id = (await _create(client))["run_id"]
    resp = await client.get(f"/api/runs/{run_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == run_id
    assert data["status"] == "CREATED"
    assert data["problem"]["description"] == "Design a rate limiter"


async def test_get_run_not_found(client: AsyncClient) -> None:
    resp = await client.get(f"/api/runs/{uuid.uuid4()}")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "not_found"


async def test_list_runs_paginated(client: AsyncClient) -> None:
    for i in range(3):
        await _create(client, f"problem {i}")
    resp = await client.get("/api/runs", params={"limit": 2, "offset": 0})
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 3
    assert len(data["items"]) == 2


async def test_sse_returns_run_created(client: AsyncClient) -> None:
    run_id = (await _create(client))["run_id"]
    # follow=false: drain stored events then close (ASGI test transport can't stream forever)
    resp = await client.get(f"/api/runs/{run_id}/events", params={"follow": "false"})
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/event-stream")
    lines = resp.text.splitlines()
    assert "event: RUN_CREATED" in lines
    assert any(line.startswith("id: ") for line in lines)


async def test_sse_last_event_id_skips_seen(client: AsyncClient) -> None:
    run_id = (await _create(client))["run_id"]
    first = await client.get(f"/api/runs/{run_id}/events", params={"follow": "false"})
    event_id = next(line[4:] for line in first.text.splitlines() if line.startswith("id: "))
    resp = await client.get(
        f"/api/runs/{run_id}/events",
        params={"follow": "false"},
        headers={"Last-Event-ID": event_id},
    )
    assert "event: RUN_CREATED" not in resp.text.splitlines()


async def test_sse_unknown_run(client: AsyncClient) -> None:
    resp = await client.get(f"/api/runs/{uuid.uuid4()}/events", params={"follow": "false"})
    assert resp.status_code == 404
