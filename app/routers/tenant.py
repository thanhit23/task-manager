from fastapi import APIRouter

from app.dependencies import CurrentUser, SessionDep
from sqlalchemy.sql.functions import user

from app.repositories.tenant import TenantRepository
from app.schemas import TenantRead, ErrorResponse
from app.routers.health import router

router = APIRouter(tags=["tenants"])

@router.get("/tenants", response_model=list[TenantRead], responses={401: {"model": ErrorResponse}})
async def list_tenants(user: CurrentUser, session: SessionDep) -> list[TenantRead]:
  memberships = await TenantRepository(session).list_membership_for_user(user.id)

  return [
    TenantRead(id=m.tenant.id, name=m.tenant.name, task_limit=m.tenant.task_limit, role=m.role)
    for m in memberships
  ]
