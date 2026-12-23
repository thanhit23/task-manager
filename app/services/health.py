from app.repositories.health import HealthRepository
from sqlalchemy.ext.asyncio import AsyncSession

class HealthService:
  def __init__(self, session: AsyncSession) -> None:
    self.session = session
    self.health = HealthRepository(session)

  async def health_ready(self) -> bool:
    return await self.health.health_ready()
