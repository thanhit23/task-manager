import logging

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger("db-health")

class HealthRepository:
  def __init__(self, session: AsyncSession) -> None:
    self.session = session

  async def health_ready(self) -> bool:
    try:
      await self.session.execute(text("SELECT 1"))
      return True
    except Exception as e:
      logger.warning("Database connection failed", exc_info=e)
      return False
