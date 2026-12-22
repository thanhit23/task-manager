import asyncio

from app.config import get_settings
from app.database import build_engine, build_session_factory
from app.models import TaskStatus
from app.repositories.task import TaskRepository
from app.schemas import TenantContext


async def main() -> None:
  engine = build_engine(get_settings())
  factory = build_session_factory(engine)
  alice_in_a = TenantContext(user_id=1, tenant_id=100, role="ADMIN")
  alice_in_b = TenantContext(user_id=1, tenant_id=200, role="MEMBER")
  async with factory() as session:
    repo_a = TaskRepository(session, alice_in_a)
    task = await repo_a.create(title="Hello", description=None, status=TaskStatus.TODO)
    print("created:", task.id, task.tenant_id, task.created_at)
    print("A sees it:", await repo_a.get_by_id(task.id) is not None)
    print("B sees it:", await TaskRepository(session, alice_in_b).get_by_id(task.id) is not None)
    print("B deletes it:", await TaskRepository(session, alice_in_b).delete(task.id))
    await session.rollback()  # không giữ dữ liệu thử
  await engine.dispose()


asyncio.run(main())