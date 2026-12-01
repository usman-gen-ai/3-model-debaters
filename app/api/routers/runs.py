import uuid
from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import RunServiceDep
from app.schemas.common import Page
from app.schemas.run import RunCreate, RunCreated, RunDetail, RunOut

router = APIRouter(prefix="/api/runs", tags=["runs"])


@router.post("", response_model=RunCreated, status_code=201)
async def create_run(body: RunCreate, svc: RunServiceDep) -> RunCreated:
    run = await svc.create_run(title=body.title, problem=body.problem)
    return RunCreated(run_id=run.id, status=run.status)


@router.get("", response_model=Page[RunOut])
async def list_runs(
    svc: RunServiceDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[RunOut]:
    runs, total = await svc.list_runs(limit=limit, offset=offset)
    return Page[RunOut](
        items=[RunOut.model_validate(r) for r in runs], total=total, limit=limit, offset=offset
    )


@router.get("/{run_id}", response_model=RunDetail)
async def get_run(run_id: uuid.UUID, svc: RunServiceDep) -> RunDetail:
    run = await svc.get_run(run_id)
    return RunDetail.model_validate(run)
