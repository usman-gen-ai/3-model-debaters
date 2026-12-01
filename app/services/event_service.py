import asyncio
import uuid
from collections.abc import AsyncIterator
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import TERMINAL_STATUSES, Event, Run


class EventService:
    """Persist-first event log. Events are only ever *read* from the `events` table."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._factory = session_factory

    @staticmethod
    async def add(
        session: AsyncSession, run_id: uuid.UUID, type_: str, payload: dict[str, Any] | None = None
    ) -> Event:
        """Add an event inside the caller's transaction (caller commits)."""
        event = Event(run_id=run_id, type=type_, payload=payload or {})
        session.add(event)
        await session.flush()
        return event

    async def run_exists(self, run_id: uuid.UUID) -> bool:
        async with self._factory() as session:
            return (await session.scalar(select(Run.id).where(Run.id == run_id))) is not None

    async def stream(
        self,
        run_id: uuid.UUID,
        after_id: int = 0,
        follow: bool = True,
        poll_interval: float = 0.5,
        batch_size: int = 200,
    ) -> AsyncIterator[Event]:
        """Yield events with id > after_id in order, polling the DB.

        Ends when (follow=False and drained) or (run is terminal and drained).
        Each poll uses a short-lived session so no connection is held while idle.
        """
        cursor = after_id
        while True:
            async with self._factory() as session:
                # Read status BEFORE events: if terminal and no newer rows, we are truly done.
                status = await session.scalar(select(Run.status).where(Run.id == run_id))
                rows = (
                    await session.scalars(
                        select(Event)
                        .where(Event.run_id == run_id, Event.id > cursor)
                        .order_by(Event.id)
                        .limit(batch_size)
                    )
                ).all()
            for row in rows:
                cursor = row.id
                yield row
            if rows:
                continue
            if not follow or status is None or status in TERMINAL_STATUSES:
                return
            await asyncio.sleep(poll_interval)
