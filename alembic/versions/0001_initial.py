"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-12-01
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _pk() -> sa.Column:
    return sa.Column("id", sa.Uuid(), primary_key=True)


def _created() -> sa.Column:
    return sa.Column(
        "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
    )


def _run_fk() -> sa.Column:
    return sa.Column(
        "run_id", sa.Uuid(), sa.ForeignKey("runs.id", ondelete="CASCADE"), nullable=False
    )


def _proposal_fk(name: str) -> sa.Column:
    return sa.Column(
        name, sa.Uuid(), sa.ForeignKey("proposals.id", ondelete="SET NULL"), nullable=True
    )


def _enum(name: str, *values: str) -> sa.Enum:
    return sa.Enum(*values, name=name, native_enum=False, length=32)


def _jsonb(name: str, default: str, nullable: bool = False) -> sa.Column:
    if nullable:
        return sa.Column(name, postgresql.JSONB(), nullable=True)
    return sa.Column(
        name, postgresql.JSONB(), nullable=False, server_default=sa.text(f"'{default}'::jsonb")
    )


def upgrade() -> None:
    op.create_table(
        "problems",
        _pk(),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        _created(),
    )

    op.create_table(
        "runs",
        _pk(),
        sa.Column(
            "problem_id",
            sa.Uuid(),
            sa.ForeignKey("problems.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "status",
            _enum("run_status", "CREATED", "RUNNING", "COMPLETED", "DEADLOCKED",
                  "BUDGET_STOPPED", "FAILED"),
            nullable=False,
        ),
        sa.Column("current_round", sa.Integer(), nullable=False),
        sa.Column("max_rounds", sa.Integer(), nullable=False),
        sa.Column("budget_limit_usd", sa.Float(), nullable=False),
        sa.Column("budget_used_usd", sa.Float(), nullable=False),
        sa.Column("observer_enabled", sa.Boolean(), nullable=False),
        sa.Column("stop_reason", sa.String(255), nullable=True),
        sa.Column("final_proposal_id", sa.Uuid(), nullable=True),  # FK added below (cycle)
        _jsonb("config_snapshot", "{}"),
        sa.Column("error", sa.Text(), nullable=True),
        _created(),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_runs_problem_id", "runs", ["problem_id"])
    op.create_index("ix_runs_status", "runs", ["status"])
    op.create_index("ix_runs_created_at", "runs", ["created_at"])

    op.create_table(
        "criteria",
        _pk(),
        _run_fk(),
        sa.Column("code", sa.String(32), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.UniqueConstraint("run_id", "code", "version", name="uq_criteria_run_code_version"),
    )
    op.create_index("ix_criteria_run_id", "criteria", ["run_id"])

    op.create_table(
        "proposals",
        _pk(),
        _run_fk(),
        sa.Column("round_number", sa.Integer(), nullable=False),
        sa.Column("author_agent", sa.String(64), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        _jsonb("structured", "{}", nullable=True),
        _proposal_fk("parent_proposal_id"),
        _created(),
    )
    op.create_index("ix_proposals_run_round", "proposals", ["run_id", "round_number"])

    op.create_foreign_key(
        "fk_runs_final_proposal_id",
        "runs",
        "proposals",
        ["final_proposal_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.create_table(
        "messages",
        _pk(),
        _run_fk(),
        sa.Column("round_number", sa.Integer(), nullable=False),
        sa.Column("agent", sa.String(64), nullable=False),
        sa.Column("message_type", _enum("message_type", "CRITIQUE", "OTHER"), nullable=False),
        _proposal_fk("target_proposal_id"),
        sa.Column("content", sa.Text(), nullable=False),
        _jsonb("structured", "{}", nullable=True),
        _created(),
    )
    op.create_index("ix_messages_run_round", "messages", ["run_id", "round_number"])

    op.create_table(
        "votes",
        _pk(),
        _run_fk(),
        sa.Column("round_number", sa.Integer(), nullable=False),
        sa.Column("voter_agent", sa.String(64), nullable=False),
        _jsonb("scores", "{}"),
        _jsonb("criteria_missed", "[]"),
        _jsonb("blocking_objections", "[]"),
        _proposal_fk("preferred_proposal_id"),
        sa.Column("valid", sa.Boolean(), nullable=False),
        _jsonb("raw", "{}", nullable=True),
        _created(),
    )
    op.create_index("ix_votes_run_round", "votes", ["run_id", "round_number"])

    op.create_table(
        "observer_flags",
        _pk(),
        _run_fk(),
        sa.Column("round_number", sa.Integer(), nullable=False),
        sa.Column("flag_type", sa.String(64), nullable=False),
        sa.Column(
            "severity", _enum("flag_severity", "critical", "major", "minor"), nullable=False
        ),
        sa.Column("target", sa.String(255), nullable=True),
        sa.Column("description", sa.Text(), nullable=False),
        _created(),
    )
    op.create_index("ix_observer_flags_run_round", "observer_flags", ["run_id", "round_number"])

    op.create_table(
        "round_results",
        _pk(),
        _run_fk(),
        sa.Column("round_number", sa.Integer(), nullable=False),
        _proposal_fk("candidate_proposal_id"),
        sa.Column("consensus_type", _enum("consensus_type", "A", "B", "NONE"), nullable=False),
        sa.Column(
            "decision",
            _enum("round_decision", "CONTINUE", "STOP_CONSENSUS", "STOP_ROUND_CAP", "STOP_BUDGET"),
            nullable=False,
        ),
        _jsonb("details", "{}"),
        _created(),
        sa.UniqueConstraint("run_id", "round_number", name="uq_round_results_run_round"),
    )

    op.create_table(
        "model_calls",
        _pk(),
        _run_fk(),
        sa.Column("round_number", sa.Integer(), nullable=False),
        sa.Column("agent", sa.String(64), nullable=False),
        sa.Column("model_id", sa.String(255), nullable=False),
        sa.Column("input_tokens", sa.Integer(), nullable=False),
        sa.Column("output_tokens", sa.Integer(), nullable=False),
        sa.Column("cost_usd", sa.Float(), nullable=False),
        sa.Column("latency_ms", sa.Integer(), nullable=False),
        _created(),
    )
    op.create_index("ix_model_calls_run_round", "model_calls", ["run_id", "round_number"])

    op.create_table(
        "events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        _run_fk(),
        sa.Column("type", sa.String(64), nullable=False),
        _jsonb("payload", "{}"),
        _created(),
    )
    op.create_index("ix_events_run_id_id", "events", ["run_id", "id"])


def downgrade() -> None:
    op.drop_table("events")
    op.drop_table("model_calls")
    op.drop_table("round_results")
    op.drop_table("observer_flags")
    op.drop_table("votes")
    op.drop_table("messages")
    op.drop_constraint("fk_runs_final_proposal_id", "runs", type_="foreignkey")
    op.drop_table("proposals")
    op.drop_table("criteria")
    op.drop_table("runs")
    op.drop_table("problems")
