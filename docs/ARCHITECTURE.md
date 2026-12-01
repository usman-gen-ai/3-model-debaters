# MindShare – Architecture (skeleton)

```
HTTP ──> APIRouter (thin) ──> Service (business logic) ──> SQLAlchemy AsyncSession ──> PostgreSQL
                                   └─> EventService.add()  (same transaction)
SSE  ──> events router ──> EventService.stream() ──polls──> events table
```

## Layers
- `app/api/routers/*` – HTTP only: parse input, call a service, shape output. No business logic.
- `app/api/deps.py` – dependency injection (session factory, session, services, settings).
- `app/services/*` – `RunService` (create/get/list runs) and `EventService` (append + stream events).
- `app/db/*` – async engine/sessionmaker, declarative models (`Mapped[]`).
- `app/storage/*` – `StorageService` ABC with `LocalFileStorage` and `S3Storage` (boto3 via `asyncio.to_thread`); `factory.get_storage()` selects by `STORAGE_BACKEND`.
- `app/core/*` – settings, logging, request-ID middleware, error types.
- `app/runner`, `app/agents`, `app/workflows` – empty placeholders for Prompt 2.

## Event model (persist first, then emit)
Every state change writes an `events` row in the same transaction as the change. SSE clients never
receive in-memory events; `EventService.stream()` polls `events` (every 0.5 s) ordered by the
bigserial `id`, and resumes from `Last-Event-ID`. The stream closes when the run is terminal and
drained, or immediately after draining when `?follow=false`.

## Data model
`problems 1─* runs`; `runs 1─* {criteria, proposals, messages, votes, observer_flags, round_results,
model_calls, events}`. `runs.final_proposal_id → proposals.id` forms a cycle with
`proposals.run_id → runs.id`; it is created as a separate FK (`use_alter`) after both tables exist.

## Configuration
All via `pydantic-settings` (`.env`). Model IDs are never hard-coded. A snapshot of thresholds,
limits and model IDs is stored in `runs.config_snapshot` at creation.
