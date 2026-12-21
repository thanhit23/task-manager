

from contextlib import asynccontextmanager
from fastapi import Request

from collections.abc import AsyncIterator
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from app.config import Settings

def build_engine(settings: Settings, database_url: str | None = None) -> AsyncEngine:
  return create_async_engine(
    database_url or settings.database_url,
    pool_size=settings.db_pool_size,
    max_overflow=settings.db_max_overflow,
    pool_timeout=settings.db_pool_timeout,
    pool_pre_ping=settings.db_pool_pre_ping,
    echo=settings.db_echo,
  )

def build_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
  return async_sessionmaker(
    engine,
    expire_on_commit=False,
  )

async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
  session_factory: async_sessionmaker[AsyncSession] = request.app.state.session_factory
  async with session_factory() as session:
    try:
      yield session
    except BaseException:
      await session.rollback()
      raise


@asynccontextmanager
async def unit_of_work(session: AsyncSession) -> AsyncIterator[AsyncSession]:
  try:
    yield session
    await session.commit()
  except BaseException:
    await session.rollback()
    raise
