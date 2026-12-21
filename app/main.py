import logging

from fastapi import FastAPI

from app.lifespan import make_lifespan
from app.config import Settings, get_settings
from app.routers import health
from app.routers import tasks
from app.exceptions import register_exception_handlers

def create_app(settings: Settings | None = None) -> FastAPI:
  settings = settings or get_settings()
  logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
  )
  app = FastAPI(
    title=settings.app_name,
    description="Learning project. **Mock authentication**: X-User-ID is trusted as-is.",
    lifespan=make_lifespan(settings),
  )
  register_exception_handlers(app)
  app.include_router(health.router)
  app.include_router(tasks.router)

  return app

app = create_app()
