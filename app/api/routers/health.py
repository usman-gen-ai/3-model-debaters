from fastapi import APIRouter
from sqlalchemy import text

from app.api.deps import SessionDep
from app.core.errors import ServiceUnavailableError
from app.schemas.common import HealthResponse

router = APIRouter(prefix="/health", tags=["health"])


@router.get("", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok")


@router.get("/db", response_model=HealthResponse)
async def health_db(session: SessionDep) -> HealthResponse:
    try:
        await session.execute(text("SELECT 1"))
    except Exception as exc:
        raise ServiceUnavailableError(f"Database unavailable: {exc.__class__.__name__}") from exc
    return HealthResponse(status="ok")
