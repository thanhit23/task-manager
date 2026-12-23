from collections.abc import Mapping, AsyncIterator
from typing import Any

from sqlalchemy import ColumnElement, Select, func, select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Task, TaskStatus
from app.schemas import TenantContext

UPDATABLE_FIELDS: frozenset[str] = frozenset(["title", "description", "status", "due_date"])

class TaskRepository:
  def __init__(self, session: AsyncSession, context: TenantContext) -> None:
    self.session = session
    self.context = context

  def _tenant_filter(self) -> ColumnElement[bool]:
    return Task.tenant_id == self.context.tenant_id

  def _filtered(
    self,
    status: TaskStatus | None,
    q: str | None,
    created_by: int | None = None,
    overdue: bool = False
  ) -> Select[tuple[Task]]:
    stmt = select(Task).where(self._tenant_filter())

    if status is not None:
      stmt = stmt.where(Task.status == status)

    if created_by is not None:
      stmt = stmt.where(Task.created_by == created_by)

    if overdue:
      stmt = stmt.where(Task.due_date < func.now())

    if q:
      pattern = f"%{q}%"
      stmt = stmt.where(Task.title.ilike(pattern) | Task.description.ilike(pattern))
    
    return stmt
  
  async def get_all(
    self, *,
    offset: int = 0,
    limit: int = 20,
    status: TaskStatus | None = None,
    q: str | None = None,
    created_by: int | None = None,
    overdue: bool = False,
    newest_first: bool = True,
    last_updated_first: bool = False
  ) -> list[Task]:
    order = Task.updated_at.desc() if last_updated_first else Task.created_at.desc()
    tie_breaker = Task.id.desc() if newest_first else Task.id.asc()
    stmt = self._filtered(status, q, created_by, overdue).order_by(order, tie_breaker).offset(offset).limit(limit)
    
    return list((await self.session.scalars(stmt)).all())
      
  async def count(self, *, status: TaskStatus | None = None, q: str | None = None) -> int:
    stmt = select(func.count()).select_from(self._filtered(status, q).subquery())

    return int(await self.session.scalar(stmt) or 0)

  async def get_by_id(self, task_id: int, created_by: int | None = None) -> Task | None:
    stmt = select(Task).where(Task.id == task_id, self._tenant_filter())
    if created_by is not None:
      stmt = stmt.where(Task.created_by == created_by)

    return (await self.session.scalars(stmt)).one_or_none()

  async def create(self, *, title: str, description: str | None, status: TaskStatus, due_date: str | None) -> Task:
    task = Task(
      tenant_id=self.context.tenant_id,
      created_by=self.context.user_id,
      title=title,
      description=description,
      status=status,
      due_date=due_date,
    )
    self.session.add(task)
    await self.session.flush()
    return task

  async def update(self, task_id: int, changes: Mapping[str, Any]) -> Task | None:
    task = await self.get_by_id(task_id)
    if task is None:
      return None
    for field, value in changes.items():
      if field not in UPDATABLE_FIELDS:
        raise ValueError(f"Field {field!r} is not updatable")
      setattr(task, field, value)
    await self.session.flush()
    await self.session.refresh(task)
    return task

  async def delete(self, task_id: int) -> bool:
    stmt = delete(Task).where(Task.id == task_id, self._tenant_filter()).returning(Task.id)
    return (await self.session.scalar(stmt)) is not None

  async def stream_batches(self, batch_size: int = 100) -> AsyncIterator[list[Task]]:
    stmt = (
      select(Task)
      .where(self._tenant_filter())
      .order_by(Task.created_at, Task.id)
      .execution_options(yield_per=batch_size)
    )
    result = await self.session.stream_scalars(stmt)
    async for batch in result.partitions(batch_size):
      yield list(batch)
