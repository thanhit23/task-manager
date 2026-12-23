from turtle import done
from typing import Literal
from datetime import datetime

from app.models import MembershipRole, TaskStatus
from pydantic import BaseModel, ConfigDict, Field, field_validator

class TenantContext(BaseModel):
  model_config = ConfigDict(frozen=True)

  user_id: int
  tenant_id: int
  role: MembershipRole

  @property
  def is_admin(self) -> bool:
    return self.role is MembershipRole.ADMIN

class _StrictInput(BaseModel):
  model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

class TaskCreate(_StrictInput):
  title: str | None = Field(min_length=1, max_length=200)
  description: str | None = Field(default=None, max_length=5000)
  status: TaskStatus | None = None

class TaskUpdate(_StrictInput):
  title: str | None = Field(default=None, min_length=1, max_length=200)
  description: str | None = Field(default=None, max_length=5000)
  status: TaskStatus | None = None

  @field_validator("title")
  @classmethod
  def title_not_null(cls, value: str | None) -> str | None:
    if value is None:
      raise ValueError("title cannot be null")
    return value

class TaskRead(BaseModel):
  model_config = ConfigDict(from_attributes=True)

  id: int
  tenant_id: int
  created_by: int
  title: str
  description: str | None
  status: TaskStatus
  created_at: datetime
  updated_at: datetime

class TaskPage(BaseModel):
  items: list[TaskRead]
  total: int
  page: int
  page_size: int

class TaskListParams(BaseModel):
  page: int = Field(default=1, ge=1)
  page_size: int = Field(default=20, ge=1, le=100)
  status: TaskStatus | None = None
  q: str | None = Field(default=None, min_length=1, max_length=100)
  created_by: int | None = None
  sort: Literal["created_at", "-created_at"] = "-created_at"

class TenantRead(BaseModel):
  id: int
  name: str
  task_limit: int
  role: MembershipRole

class StatisticsRead(BaseModel):
  tenant_id: int
  total: int
  todo: int
  in_progress: int
  done: int
  task_limit: int

class HealthRead(BaseModel):
  status: Literal["ok"]
  pid: int

class HealthReady(BaseModel):
  status: Literal["ok"] = "ok"

class ErrorResponse(BaseModel):
  error_code: str
  message: str
  request_id: str
