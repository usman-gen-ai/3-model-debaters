import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.db.models import RunStatus


class RunCreate(BaseModel):
    title: str | None = Field(default=None, max_length=255)
    problem: str = Field(min_length=1)


class RunCreated(BaseModel):
    run_id: uuid.UUID
    status: RunStatus


class ProblemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    description: str
    created_at: datetime


class RunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    problem_id: uuid.UUID
    status: RunStatus
    current_round: int
    max_rounds: int
    budget_limit_usd: float
    budget_used_usd: float
    observer_enabled: bool
    stop_reason: str | None
    final_proposal_id: uuid.UUID | None
    config_snapshot: dict[str, Any]
    error: str | None
    created_at: datetime
    started_at: datetime | None
    ended_at: datetime | None


class RunDetail(RunOut):
    problem: ProblemOut
