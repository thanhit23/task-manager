import argparse
import asyncio

from sqlalchemy import text, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.services.task import TaskService
from app.schemas import TenantContext, TaskCreate
from app.config import get_settings
from app.database import build_engine, build_session_factory
from app.models import Membership, MembershipRole, Tenant, User, TaskStatus, Task

USERS = [
  {"id": 1, "name": "Alice", "email": "alice@example.com"},
  {"id": 2, "name": "Bob", "email": "bob@example.com"},
  {"id": 3, "name": "Charlie", "email": "charlie@example.com"},
]
TENANTS = [
  {"id": 100, "name": "Company A", "task_limit": 10},
  {"id": 200, "name": "Company B", "task_limit": 10},
]
MEMBERSHIPS = [
  {"user_id": 1, "tenant_id": 100, "role": MembershipRole.ADMIN},
  {"user_id": 1, "tenant_id": 200, "role": MembershipRole.MEMBER},
  {"user_id": 2, "tenant_id": 100, "role": MembershipRole.MEMBER},
  {"user_id": 3, "tenant_id": 200, "role": MembershipRole.ADMIN},
]
TASKS = [
  (100, 1, "Set up CI pipeline", "GitHub Actions + Ruff + Pytest", TaskStatus.DONE),
  (100, 1, "Design database schema", "Users, Tenants, Memberships, Tasks", TaskStatus.IN_PROGRESS),
  (100, 2, "Write API docs", None, TaskStatus.TODO),
  (100, 2, "Review pull request #12", "Check tenant filters", TaskStatus.TODO),
  (200, 3, "Plan Q1 roadmap", "Company B planning", TaskStatus.TODO),
  (200, 3, "Hire backend engineer", None, TaskStatus.IN_PROGRESS),
  (200, 1, "Migrate billing data", "Alice helps Company B", TaskStatus.DONE),
]

async def seed(session_factory: async_sessionmaker[AsyncSession]) -> dict[str, int]:
  async with session_factory() as session:
    await session.execute(insert(User).values(USERS).on_conflict_do_nothing(index_elements=["id"]))
    await session.execute(insert(Tenant).values(TENANTS).on_conflict_do_nothing(index_elements=["id"]))
    await session.execute(
      insert(Membership).values(MEMBERSHIPS).on_conflict_do_nothing(constraint="uq_memberships_user_tenant")
    )
    # Ta tự chọn id -> sequence không biết -> đẩy sequence vượt qua max(id)
    for table in ("users", "tenants"):
      await session.execute(
        text(f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), (SELECT max(id) FROM {table}))")
      )
    await session.commit()
  
    created = 0
    for tenant_id, user_id, title, description, status in TASKS:
      async with session_factory() as session:
        exists = await session.scalar(select(Task.id).where(Task.tenant_id == tenant_id, Task.title == title))
        if exists is not None:
          continue
        membership = await session.scalar(
          select(Membership).where(Membership.user_id == user_id, Membership.tenant_id == tenant_id))
        ctx = TenantContext(user_id=user_id, tenant_id=tenant_id, role=membership.role)
        await TaskService(session, ctx).create_task(
          TaskCreate(title=title, description=description, status=status)
        )
        created += 1
  return {"users": len(USERS), "tenants": len(TENANTS)}


async def main(database_url: str | None) -> None:
  engine = build_engine(get_settings(), database_url)
  try:
    print(f"Seed complete: {await seed(build_session_factory(engine))}")
  finally:
    await engine.dispose()


if __name__ == "__main__":
  parser = argparse.ArgumentParser()
  parser.add_argument("--database-url", default=None)
  asyncio.run(main(parser.parse_args().database_url))