from sqlalchemy.ext.asyncio import AsyncSession

from app.database import unit_of_work
from app.exceptions import InsufficientRole, TaskNotFound, TaskQuotaExceeded, TenantAccessDenied
from app.models import Task
from app.repositories.task import TaskRepository
from app.repositories.tenant import TenantRepository
from app.utils.decorators import log_execution_time
from app.schemas import TaskCreate, TaskListParams, TaskPage, TaskRead, TaskUpdate, TenantContext


class TaskService:
  def __init__(self, session: AsyncSession, context: TenantContext) -> None:
    self.session = session
    self.context = context
    self.tasks = TaskRepository(session, context)
    self.tenants = TenantRepository(session)

  async def list_tasks(self, params: TaskListParams) -> TaskPage:
    offset = (params.page - 1) * params.page_size
    items = await self.tasks.get_all(
      offset=offset,
      limit=params.page_size,
      status=params.status,
      q=params.q,
      created_by=params.created_by,
      overdue=params.overdue,
      newest_first=params.sort == "-created_at",
      last_updated_first=params.sort == "-updated_at"
    )
    total = await self.tasks.count(status=params.status, q=params.q)

    return TaskPage(
      items=[TaskRead.model_validate(t) for t in items],
      total=total,
      page=params.page,
      page_size=params.page_size
    )

  async def get_task(self, task_id: int, created_by: int | None = None) -> Task:
    task = await self.tasks.get_by_id(task_id, created_by)
    return task

  @log_execution_time
  async def create_task(self, data: TaskCreate) -> Task:
    async with unit_of_work(self.session):
      tenant = await self.tenants.lock_tenant(self.context.tenant_id)
      if tenant is None:
        raise TenantAccessDenied("Tenant does not exist")
      current = await self.tasks.count()
      if current >= tenant.task_limit:
        raise TaskQuotaExceeded(f"Tenant task limit reached ({current}/{tenant.task_limit})")

      return await self.tasks.create(
        title=data.title,
        description=data.description,
        status=data.status,
        due_date=data.due_date
      )

  async def update_task(self, task_id: int, data: TaskUpdate) -> Task:
    changes = data.model_dump(exclude_unset=True)
    async with unit_of_work(self.session):
      task = await self.tasks.update(task_id, changes)
      if task is None:
        raise TaskNotFound()
      return task

  async def delete_task(self, task_id: int) -> None:
    if not self.context.is_admin:
      raise InsufficientRole()
    async with unit_of_work(self.session):
      if not await self.tasks.delete(task_id):
        raise TaskNotFound()
