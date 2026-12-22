import asyncio
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import StatisticsTimeout
from app.models import Task, TaskStatus, Tenant
from app.schemas import StatisticsRead, TenantContext
from app.utils.decorators import log_execution_time

SessionFactory = Callable[[], AbstractAsyncContextManager[AsyncSession]]


async def _count(
  session_factory: SessionFactory,
  semaphore: asyncio.Semaphore,
  tenant_id: int,
  status: TaskStatus | None
) -> int:
  async with semaphore, session_factory() as session:
    stmt = select(func.count()).select_from(Task).where(Task.tenant_id == tenant_id)
    if status is not None:
      stmt = stmt.where(Task.status == status)
    return int((await session.scalar(stmt)) or 0)


@log_execution_time
async def get_statistics(
  session_factory: SessionFactory,
  context: TenantContext,
  *,
  semaphore: asyncio.Semaphore,
  timeout_seconds: float,
  task_limit: int
) -> StatisticsRead:
    tid = context.tenant_id
    try:
      async with asyncio.timeout(timeout_seconds):
        async with asyncio.TaskGroup() as tg:
          total = tg.create_task(_count(session_factory, semaphore, tid, None))
          todo = tg.create_task(_count(session_factory, semaphore, tid, TaskStatus.TODO))
          in_progress = tg.create_task(_count(session_factory, semaphore, tid, TaskStatus.IN_PROGRESS))
          done = tg.create_task(_count(session_factory, semaphore, tid, TaskStatus.DONE))
    except TimeoutError as exc:
      raise StatisticsTimeout(f"Statistics did not finish within {timeout_seconds}s") from exc
    return StatisticsRead(
      tenant_id=tid,
      total=total.result(),
      todo=todo.result(),
      in_progress=in_progress.result(),
      done=done.result(),
      task_limit=task_limit
    )

async def get_task_limit(session: AsyncSession, tenant_id: int) -> int:
  tenant = await session.get(Tenant, tenant_id)
  return tenant.task_limit if tenant else 0
