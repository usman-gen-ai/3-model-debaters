import enum
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


class RunStatus(enum.StrEnum):
    CREATED = "CREATED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    DEADLOCKED = "DEADLOCKED"
    BUDGET_STOPPED = "BUDGET_STOPPED"
    FAILED = "FAILED"


TERMINAL_STATUSES = frozenset(
    {RunStatus.COMPLETED, RunStatus.DEADLOCKED, RunStatus.BUDGET_STOPPED, RunStatus.FAILED}
)


class MessageType(enum.StrEnum):
    CRITIQUE = "CRITIQUE"
    OTHER = "OTHER"


class FlagSeverity(enum.StrEnum):
    critical = "critical"
    major = "major"
    minor = "minor"


class ConsensusType(enum.StrEnum):
    A = "A"
    B = "B"
    NONE = "NONE"


class RoundDecision(enum.StrEnum):
    CONTINUE = "CONTINUE"
    STOP_CONSENSUS = "STOP_CONSENSUS"
    STOP_ROUND_CAP = "STOP_ROUND_CAP"
    STOP_BUDGET = "STOP_BUDGET"


def _enum(py_enum: type[enum.Enum], name: str) -> Enum:
    # Stored as VARCHAR (no native PG enum type) to keep migrations simple.
    return Enum(py_enum, name=name, native_enum=False, length=32)


def _uuid_pk() -> Mapped[uuid.UUID]:
    return mapped_column(Uuid, primary_key=True, default=uuid.uuid4)


def _created_at() -> Mapped[datetime]:
    return mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now()
    )


def _run_fk() -> Mapped[uuid.UUID]:
    return mapped_column(Uuid, ForeignKey("runs.id", ondelete="CASCADE"), nullable=False)


class Problem(Base):
    __tablename__ = "problems"

    id: Mapped[uuid.UUID] = _uuid_pk()
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = _created_at()


class Run(Base):
    __tablename__ = "runs"
    __table_args__ = (
        Index("ix_runs_problem_id", "problem_id"),
        Index("ix_runs_status", "status"),
        Index("ix_runs_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    problem_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("problems.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[RunStatus] = mapped_column(
        _enum(RunStatus, "run_status"), nullable=False, default=RunStatus.CREATED
    )
    current_round: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_rounds: Mapped[int] = mapped_column(Integer, nullable=False)
    budget_limit_usd: Mapped[float] = mapped_column(Float, nullable=False)
    budget_used_usd: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    observer_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    stop_reason: Mapped[str | None] = mapped_column(String(255))
    final_proposal_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey(
            "proposals.id", ondelete="SET NULL", use_alter=True, name="fk_runs_final_proposal_id"
        ),
    )
    config_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = _created_at()
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    problem: Mapped[Problem] = relationship(lazy="selectin")


class Criterion(Base):
    __tablename__ = "criteria"
    __table_args__ = (
        UniqueConstraint("run_id", "code", "version", name="uq_criteria_run_code_version"),
        Index("ix_criteria_run_id", "run_id"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    run_id: Mapped[uuid.UUID] = _run_fk()
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class Proposal(Base):
    __tablename__ = "proposals"
    __table_args__ = (Index("ix_proposals_run_round", "run_id", "round_number"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    run_id: Mapped[uuid.UUID] = _run_fk()
    round_number: Mapped[int] = mapped_column(Integer, nullable=False)
    author_agent: Mapped[str] = mapped_column(String(64), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    structured: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    parent_proposal_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("proposals.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = _created_at()


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (Index("ix_messages_run_round", "run_id", "round_number"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    run_id: Mapped[uuid.UUID] = _run_fk()
    round_number: Mapped[int] = mapped_column(Integer, nullable=False)
    agent: Mapped[str] = mapped_column(String(64), nullable=False)
    message_type: Mapped[MessageType] = mapped_column(
        _enum(MessageType, "message_type"), nullable=False
    )
    target_proposal_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("proposals.id", ondelete="SET NULL")
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    structured: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = _created_at()


class Vote(Base):
    __tablename__ = "votes"
    __table_args__ = (Index("ix_votes_run_round", "run_id", "round_number"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    run_id: Mapped[uuid.UUID] = _run_fk()
    round_number: Mapped[int] = mapped_column(Integer, nullable=False)
    voter_agent: Mapped[str] = mapped_column(String(64), nullable=False)
    scores: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    criteria_missed: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    blocking_objections: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    preferred_proposal_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("proposals.id", ondelete="SET NULL")
    )
    valid: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    raw: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = _created_at()


class ObserverFlag(Base):
    __tablename__ = "observer_flags"
    __table_args__ = (Index("ix_observer_flags_run_round", "run_id", "round_number"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    run_id: Mapped[uuid.UUID] = _run_fk()
    round_number: Mapped[int] = mapped_column(Integer, nullable=False)
    flag_type: Mapped[str] = mapped_column(String(64), nullable=False)
    severity: Mapped[FlagSeverity] = mapped_column(
        _enum(FlagSeverity, "flag_severity"), nullable=False
    )
    target: Mapped[str | None] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = _created_at()


class RoundResult(Base):
    __tablename__ = "round_results"
    __table_args__ = (
        UniqueConstraint("run_id", "round_number", name="uq_round_results_run_round"),
    )

    id: Mapped[uuid.UUID] = _uuid_pk()
    run_id: Mapped[uuid.UUID] = _run_fk()
    round_number: Mapped[int] = mapped_column(Integer, nullable=False)
    candidate_proposal_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("proposals.id", ondelete="SET NULL")
    )
    consensus_type: Mapped[ConsensusType] = mapped_column(
        _enum(ConsensusType, "consensus_type"), nullable=False
    )
    decision: Mapped[RoundDecision] = mapped_column(
        _enum(RoundDecision, "round_decision"), nullable=False
    )
    details: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    created_at: Mapped[datetime] = _created_at()


class ModelCall(Base):
    __tablename__ = "model_calls"
    __table_args__ = (Index("ix_model_calls_run_round", "run_id", "round_number"),)

    id: Mapped[uuid.UUID] = _uuid_pk()
    run_id: Mapped[uuid.UUID] = _run_fk()
    round_number: Mapped[int] = mapped_column(Integer, nullable=False)
    agent: Mapped[str] = mapped_column(String(64), nullable=False)
    model_id: Mapped[str] = mapped_column(String(255), nullable=False)
    input_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    cost_usd: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = _created_at()


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (Index("ix_events_run_id_id", "run_id", "id"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    run_id: Mapped[uuid.UUID] = _run_fk()
    type: Mapped[str] = mapped_column(String(64), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    created_at: Mapped[datetime] = _created_at()
