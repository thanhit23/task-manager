from sqlalchemy import select

from app.models import User, Membership
from sqlalchemy.ext.asyncio import AsyncSession

class TenantRepository:
  def __init__(self, session: AsyncSession) -> None:
    self.session = session

  async def get_user(self, user_id: int) -> User | None:
    return await self.session.get(User, user_id)

  async def get_membership(self, user_id: int, tenant_id: int) -> Membership | None:
    stmt = select(Membership).where(Membership.user_id == user_id, Membership.tenant_id == tenant_id)
    result = await self.session.scalars(stmt)
    return result.one_or_none()