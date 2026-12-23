
from app.services.health import HealthService
from app.services.task import TaskService
from app.schemas import TenantContext
from app.repositories.tenant import TenantRepository
from app.exceptions import AuthenticationFailed, TenantAccessDenied, InsufficientRole
from app.models import User
from app.database import get_session
from fastapi import Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated

SessionDep = Annotated[AsyncSession, Depends(get_session)]

async def get_current_user(
  session: SessionDep,
  x_user_id: Annotated[str | None, Header()] = None,
) -> User:
  if x_user_id is None or not x_user_id.strip().isdigit():
    raise AuthenticationFailed()

  user = await TenantRepository(session).get_user(int(x_user_id))
  if user is None:
    raise AuthenticationFailed("Unknown user")
  return user

CurrentUser = Annotated[User, Depends(get_current_user)]

async def get_tenant_context(
  request: Request,
  session: SessionDep,
  user: CurrentUser,
  x_tenant_id: Annotated[int, Header(gt=0)]
) -> TenantContext:
  membership = await TenantRepository(session).get_membership(user.id, x_tenant_id)
  if membership is None:
    raise TenantAccessDenied()
  
  context = TenantContext(user_id=user.id, tenant_id=x_tenant_id, role=membership.role)
  request.state.tenant_id = context.tenant_id

  return context

TenantCtx = Annotated[TenantContext, Depends(get_tenant_context)]

async def require_admin(ctx: TenantCtx) -> TenantContext:
  if not ctx.is_admin():
    raise InsufficientRole()
  return ctx

AdminCtx = Annotated[TenantContext, Depends(require_admin)]

def get_task_service(session: SessionDep, context: TenantCtx) -> TaskService:
  return TaskService(session, context)

TaskServiceDep = Annotated[TaskService, Depends(get_task_service)]
  

def get_health_service(session: SessionDep) -> HealthService:
  return HealthService(session)

HealthServiceDep = Annotated[HealthService, Depends(get_health_service)]
