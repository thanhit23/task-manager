import os

from fastapi import APIRouter, HTTPException, status

from app.dependencies import HealthServiceDep
from app.schemas import HealthRead, HealthReady

router = APIRouter(tags=["health"])

@router.get("/health", response_model=HealthRead)
async def health() -> HealthRead:
  print(f"Health check request! PID: {os.getpid()}")
  return HealthRead(status="ok", pid=os.getpid())

@router.get("/health/ready", response_model=HealthReady, responses={503: {"description": "Database unavailable"}})
async def health_ready(service: HealthServiceDep) -> HealthReady:
  if not await service.health_ready():
    raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database unavailable")
  return HealthReady()
