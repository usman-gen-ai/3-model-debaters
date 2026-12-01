import json
import uuid
from collections.abc import AsyncIterator
from typing import Annotated, Any

from fastapi import APIRouter, Header, Query
from sse_starlette.sse import EventSourceResponse

from app.api.deps import EventServiceDep
from app.core.errors import NotFoundError
from app.schemas.event import EventOut

router = APIRouter(prefix="/api/runs", tags=["events"])


def _parse_event_id(value: str | int | None) -> int:
    try:
        return max(int(value), 0) if value is not None else 0
    except (TypeError, ValueError):
        return 0


@router.get("/{run_id}/events")
async def stream_events(
    run_id: uuid.UUID,
    events: EventServiceDep,
    last_event_id_header: Annotated[str | None, Header(alias="Last-Event-ID")] = None,
    last_event_id: Annotated[int | None, Query(ge=0)] = None,
    follow: Annotated[bool, Query(description="Keep streaming until the run ends")] = True,
) -> EventSourceResponse:
    if not await events.run_exists(run_id):
        raise NotFoundError(f"Run {run_id} not found")
    after_id = _parse_event_id(last_event_id_header or last_event_id)

    async def generator() -> AsyncIterator[dict[str, Any]]:
        async for row in events.stream(run_id, after_id=after_id, follow=follow):
            out = EventOut.model_validate(row)
            yield {
                "id": str(out.id),
                "event": out.type,
                "data": json.dumps(out.model_dump(mode="json")),
            }

    return EventSourceResponse(generator(), ping=15)
