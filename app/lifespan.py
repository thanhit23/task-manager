import asyncio
import logging
import os

from app.database import build_engine
from collections.abc import AsyncIterator
from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.config import Settings
from app.database import build_session_factory

logger = logging.getLogger("app.lifespan")

def make_lifespan(settings: Settings):
  @asynccontextmanager
  async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    engine = build_engine(settings)
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = build_session_factory(engine)
    app.state.db_semaphore = asyncio.Semaphore(settings.statistics_max_concurrency)
    logger.info("Worker %s started, engine created", os.getpid())

    try:
      yield
    finally:
      await engine.dispose()
      logger.info("Worker %s stopped, engine disposed", os.getpid())
  
  return lifespan
    
    