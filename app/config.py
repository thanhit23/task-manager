from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
  model_config = SettingsConfigDict(env_file=".env", extra="ignore")

  app_name: str = "Multi-tenant Task Management API"
  database_url: str = "postgresql+asyncpg://taskapp:taskapp@localhost:5432/task_manager"
  test_database_url: str = "postgresql+asyncpg://taskapp:taskapp@localhost:5432/task_manager_test"

  db_pool_size: int = Field(default=5, ge=1)
  db_max_overflow: int = Field(default=10, ge=0)
  db_pool_timeout: float = Field(default=30.0, gt=0)
  db_pool_pre_ping: bool = True
  db_echo: bool = False

  statistics_timeout_seconds: float = Field(default=5.0, gt=0)
  statistics_max_concurrency: int = Field(default=2, ge=1)
  export_batch_size: int = Field(default=100, ge=1)
  log_level: str = "INFO"

@lru_cache
def get_settings() -> Settings:
  return Settings()
