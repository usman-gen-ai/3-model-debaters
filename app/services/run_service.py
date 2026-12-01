import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import NotFoundError
from app.db.models import Problem, Run, RunStatus
from app.services.event_service import EventService


class RunService:
    def __init__(self, session: AsyncSession, events: EventService, settings: Settings) -> None:
        self._session = session
        self._events = events
        self._settings = settings

    async def create_run(self, title: str | None, problem: str) -> Run:
        s = self._settings
        problem_row = Problem(
            title=(title or problem.strip()[:80]) or "Untitled", description=problem
        )
        run = Run(
            problem=problem_row,
            status=RunStatus.CREATED,
            current_round=0,
            max_rounds=s.max_rounds,
            budget_limit_usd=s.budget_limit_usd,
            budget_used_usd=0.0,
            observer_enabled=True,
            config_snapshot=s.run_config_snapshot(),
        )
        self._session.add(run)
        await self._session.flush()
        await self._events.add(
            self._session,
            run.id,
            "RUN_CREATED",
            {"run_id": str(run.id), "problem_id": str(problem_row.id), "status": run.status.value},
        )
        await self._session.commit()  # persist first ...
        # TODO(prompt-2): start background runner (after commit; runner emits further events)
        return run

    async def get_run(self, run_id: uuid.UUID) -> Run:
        run = await self._session.scalar(select(Run).where(Run.id == run_id))
        if run is None:
            raise NotFoundError(f"Run {run_id} not found")
        return run

    async def list_runs(self, limit: int, offset: int) -> tuple[list[Run], int]:
        total = await self._session.scalar(select(func.count()).select_from(Run)) or 0
        rows = (
            await self._session.scalars(
                select(Run).order_by(Run.created_at.desc(), Run.id).limit(limit).offset(offset)
            )
        ).all()
        return list(rows), total
