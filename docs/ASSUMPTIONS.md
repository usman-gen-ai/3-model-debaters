# Assumptions (decisions not specified by the prompt)

1. **Enums stored as VARCHAR** (SQLAlchemy `Enum(native_enum=False)`), not native PG enum types – simpler migrations. Enum member names equal their values.
2. **Money as `Float`** (`budget_*_usd`, `cost_usd`), not `Numeric`; adequate for budget tracking at this scale.
3. **`runs.final_proposal_id`** FK is added in a separate step (`use_alter`) because of the runs↔proposals cycle; `ON DELETE SET NULL`. Child tables use `ON DELETE CASCADE` on `run_id`; other proposal references use `SET NULL`.
4. **`round_results`** has a unique `(run_id, round_number)` (one result per round); **`criteria`** unique `(run_id, code, version)`.
5. **`observer_enabled`** defaults to `true`. `current_round` starts at 0.
6. **Default title** when `title` is omitted: first 80 chars of the problem text.
7. **SSE**: payload `data` is JSON `{id, run_id, type, payload, created_at}`; SSE `event:` = event type; `id:` = events.id. `Last-Event-ID` header (or `?last_event_id=`) resumes. Extra query `?follow=false` drains stored events then closes (used by tests because httpx's ASGI transport cannot consume an endless stream). With `follow=true` the stream also closes once the run reaches a terminal status and is drained. Keep-alive ping every 15 s.
8. **SSE sessions**: each poll uses a short-lived DB session; no connection is held while idle.
9. **Run existence** is checked (404) before opening an SSE stream.
10. **Model IDs have no defaults** (empty); `CRITERIA_MODEL_ID` falls back to `OBSERVER_MODEL_ID`. `scripts/check_bedrock.py` skips unset models and fails if none are set.
11. **Prices** are explicit optional fields for names `DEBATER_1..3`, `OBSERVER`, `CRITERIA`.
12. **Storage default is `local`** (`./data/storage`); `STORAGE_BACKEND=s3` without `S3_BUCKET` raises at startup of whoever builds it. Local storage rejects path traversal.
13. **Tests** use `Base.metadata.create_all` on `TEST_DATABASE_URL` (must end in `_test` and differ from `DATABASE_URL`), recreated per test with `NullPool`. Alembic migrations are exercised by `alembic upgrade head` in the README, not by pytest.
14. **Error format**: `{"error": {"code", "message"}, "request_id"}` for app errors and unhandled 500s; FastAPI's default 422 body is kept.
15. **Request-ID**: honours incoming `X-Request-ID` (truncated to 128 chars) else generates a UUID hex; echoed in the response header and log lines.
16. **Docker**: `docker/initdb/01-create-test-db.sql` creates `mindshare_test` on first container init only (existing volumes need the manual command in the README).
17. **Dependency versions** are lower-bounded, not pinned.
18. **`strands-agents`** is listed; `strands-agents-tools` is omitted (not needed yet).
19. No auth, CORS or rate limiting (out of scope).
