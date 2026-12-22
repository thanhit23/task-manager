from app.services.export import export_tasks_csv
from fastapi.responses import StreamingResponse
from app.services.statistics import get_task_limit, get_statistics
from typing import Annotated

from fastapi import APIRouter, Path, Query, Response, status, Request

from app.dependencies import AdminCtx, TaskServiceDep, TenantCtx, SessionDep
from app.schemas import ErrorResponse, TaskCreate, TaskListParams, TaskPage, TaskRead, TaskUpdate, StatisticsRead

router = APIRouter(tags=["tasks"])
TaskId = Annotated[int, Path(gt=0)]


@router.get("/tasks", response_model=TaskPage)
async def list_tasks(service: TaskServiceDep, params: Annotated[TaskListParams, Query()]) -> TaskPage:
  return await service.list_tasks(params)


@router.post(
  "/tasks", response_model=TaskRead,
  status_code=status.HTTP_201_CREATED,
  responses={409: {"model": ErrorResponse}}
)
async def create_task(service: TaskServiceDep, body: TaskCreate) -> TaskRead:
  return TaskRead.model_validate(await service.create_task(body))


@router.get(
  "/tasks/{task_id}",
  response_model=TaskRead,
  responses={404: {"model": ErrorResponse}}
)
async def get_task(service: TaskServiceDep, task_id: TaskId) -> TaskRead:
  return TaskRead.model_validate(await service.get_task(task_id))


@router.patch(
  "/tasks/{task_id}",
  response_model=TaskRead,
  responses={404: {"model": ErrorResponse}}
)
async def update_task(service: TaskServiceDep, task_id: TaskId, body: TaskUpdate) -> TaskRead:
  return TaskRead.model_validate(await service.update_task(task_id, body))


@router.delete(
  "/tasks/{task_id}",
  status_code=status.HTTP_204_NO_CONTENT,
  responses={404: {"model": ErrorResponse}}
)
async def delete_task(_admin: AdminCtx, service: TaskServiceDep, task_id: TaskId) -> Response:
  await service.delete_task(task_id)
  return Response(status_code=status.HTTP_204_NO_CONTENT)

@router.get("/statistics", response_model=StatisticsRead, responses={504: {"model": ErrorResponse}})
async def statistics(request: Request, context: TenantCtx, session: SessionDep) -> StatisticsRead:
  state = request.app.state
  task_limit = await get_task_limit(session, context.tenant_id)
  return await get_statistics(
    state.session_factory,
    context,
    semaphore=state.db_semaphore,
    timeout_seconds=state.settings.statistics_timeout_seconds,
    task_limit=task_limit,
  )

@router.get("/export", response_class=StreamingResponse)
async def export_tasks(request: Request, context: TenantCtx) -> StreamingResponse:
    state = request.app.state
    stream = export_tasks_csv(state.session_factory, context, batch_size=state.settings.export_batch_size)
    return StreamingResponse(
      stream,
      media_type="text/csv; charset=utf-8",
      headers={
        "Content-Disposition": f'attachment; filename="tasks-tenant-{context.tenant_id}.csv"',
        "Cache-Control": "no-store"
      },
    )
