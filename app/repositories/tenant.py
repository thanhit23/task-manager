from sqlalchemy.orm import selectinload
from sqlalchemy import select

from app.models import User, Membership, Tenant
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

  async def list_membership_for_user(self, user_id: int) -> list[Membership]:
    stmt = (
      select(Membership)
      .where(Membership.user_id == user_id)
      .options(selectinload(Membership.tenant))
      .order_by(Membership.tenant_id)
    )

    return list((await self.session.scalars(stmt)).all())

  async def lock_tenant(self, tenant_id: int) -> Tenant | None:
    stmt = (
      select(Tenant)
      .where(Tenant.id == tenant_id)
      .with_for_update()
      .execution_options(populate_existing=True)
    )

    return (await self.session.scalars(stmt)).one_or_none()