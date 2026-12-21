import os
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from app.schemas import HealthRead

router = APIRouter(tags=["health"])

@router.get("/health", response_model=HealthRead)
async def health() -> HealthRead:
  print(f"Health check request! PID: {os.getpid()}")
  return HealthRead(status="ok", pid=os.getpid())
