from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import Settings, get_settings
from app.db.session import get_sessionmaker
from app.services.event_service import EventService
from app.services.run_service import RunService


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    return get_sessionmaker()


SessionFactoryDep = Annotated[async_sessionmaker[AsyncSession], Depends(get_session_factory)]


async def get_session(factory: SessionFactoryDep) -> AsyncIterator[AsyncSession]:
    async with factory() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


def get_event_service(factory: SessionFactoryDep) -> EventService:
    return EventService(factory)


EventServiceDep = Annotated[EventService, Depends(get_event_service)]


def get_run_service(
    session: SessionDep, events: EventServiceDep, settings: SettingsDep
) -> RunService:
    return RunService(session, events, settings)


RunServiceDep = Annotated[RunService, Depends(get_run_service)]
