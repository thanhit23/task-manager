from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
  ForeignKey,
  String,
  Integer,
  Enum,
  DateTime,
  func,
  Text,
  UniqueConstraint,
  CheckConstraint,
  ForeignKeyConstraint,
  Index
)
from sqlalchemy.orm import DeclarativeBase, declared_attr, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
  pass

class MembershipRole(StrEnum):
  ADMIN = "ADMIN"
  MEMBER = "MEMBER"

class TaskStatus(StrEnum):
  TODO = "TODO"
  IN_PROGRESS = "IN_PROGRESS"
  DONE = "DONE"

def _enum_column(enum_cls: type[StrEnum], name: str) -> Enum:
  return Enum(enum_cls, name=name, native_enum=False, create_constraint=True, length=20, values_callable=lambda e: [m.value for m in e])

class TenantMixin:
  @declared_attr
  def tenant_id(cls) -> Mapped[int]:
    return mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)

class User(Base):
  __tablename__ = "users"

  id: Mapped[int] = mapped_column(Integer, primary_key=True)
  name: Mapped[str] = mapped_column(String(100))
  email: Mapped[str] = mapped_column(String(255), unique=True)
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
  memberships: Mapped[list["Membership"]] = relationship(back_populates="user")

class Tenant(Base):
  __tablename__ = "tenants"
  __table_args__ = (CheckConstraint("task_limit >= 0", name="ck_tenants_task_limit_non_negative"),)

  id: Mapped[int] = mapped_column(Integer, primary_key=True)
  name: Mapped[str] = mapped_column(String(100))
  task_limit: Mapped[int] = mapped_column(Integer, default=100, server_default="100")
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
  memberships: Mapped[list["Membership"]] = relationship(back_populates="tenant")
  tasks: Mapped[list["Task"]] = relationship(back_populates="tenant")

class Membership(Base):
  __tablename__ = "memberships"
  __table_args__ = (UniqueConstraint("user_id", "tenant_id", name="uq_memberships_user_tenant"),)

  id: Mapped[int] = mapped_column(Integer, primary_key=True)
  user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
  tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id", ondelete="CASCADE"), index=True)
  role: Mapped[MembershipRole] = mapped_column(
    _enum_column(MembershipRole, "membership_role"),
    default=MembershipRole.MEMBER
  )
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
  user: Mapped[User] = relationship(back_populates="memberships")
  tenant: Mapped[Tenant] = relationship(back_populates="memberships")

class Task(TenantMixin, Base):
  __tablename__ = "tasks"
  __table_args__ = (
    ForeignKeyConstraint(
      ["created_by", "tenant_id"],
      ["memberships.user_id", "memberships.tenant_id"],
      name="fk_tasks_creator_membership"
    ),
    Index("ix_tasks_tenant_created_at", "tenant_id", "created_at"),
    Index("ix_tasks_tenant_status", "tenant_id", "status"),
  )

  id: Mapped[int] = mapped_column(Integer, primary_key=True)
  created_by: Mapped[int] = mapped_column(Integer, nullable=False)
  title: Mapped[str] = mapped_column(String(200))
  description: Mapped[str | None] = mapped_column(Text, nullable=True)
  status: Mapped[TaskStatus] = mapped_column(_enum_column(TaskStatus, "task_status"), default=TaskStatus.TODO, server_default=TaskStatus.TODO.value)
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
  updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
  tenant: Mapped["Tenant"] = relationship(back_populates="tasks")

  due_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
