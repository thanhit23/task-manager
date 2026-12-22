import subprocess
import sys
from collections.abc import AsyncIterator
from pathlib import Path

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.engine import make_url

from app.config import Settings, get_settings
from app.database import build_engine, build_session_factory
from app.main import create_app
from scripts.seed import seed

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ALICE, BOB, CHARLIE = 1, 2, 3
COMPANY_A, COMPANY_B = 100, 200


def auth(user_id: int, tenant_id: int | None = None) -> dict[str, str]:
  headers = {"X-User-ID": str(user_id)}
  if tenant_id is not None:
    headers["X-Tenant-ID"] = str(tenant_id)
  return headers


@pytest.fixture(scope="session")
def test_settings() -> Settings:
  url = get_settings().test_database_url
  if not (make_url(url).database or "").endswith("_test"):
    raise RuntimeError("Refusing to run tests on a non-test database")
  # Schema tạo bằng Alembic (không phải create_all), chạy trong subprocess
  subprocess.run(
    [sys.executable, "-m", "alembic", "-x", f"db_url={url}", "upgrade", "head"],
    cwd=PROJECT_ROOT,
    check=True,
    capture_output=True
  )

  return Settings(database_url=url, test_database_url=url)


@pytest.fixture(scope="session")
async def engine(test_settings: Settings):
  eng = build_engine(test_settings)
  yield eng
  await eng.dispose()


@pytest.fixture
async def seeded_db(engine) -> None:
  async with engine.begin() as conn:
    await conn.execute(text("TRUNCATE tasks, memberships, tenants, users RESTART IDENTITY CASCADE"))
  await seed(build_session_factory(engine))


@pytest.fixture
async def client(test_settings: Settings, seeded_db: None) -> AsyncIterator[httpx.AsyncClient]:
  app = create_app(test_settings)
  async with app.router.lifespan_context(app):  # ASGITransport không tự chạy lifespan
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as ac:
      yield ac
