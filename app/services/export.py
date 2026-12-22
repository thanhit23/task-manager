from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.repositories.task import TaskRepository
from app.schemas import TenantContext
from app.utils.csv import CSV_HEADER, format_csv_line, iter_csv_rows


async def export_tasks_csv(
  session_factory: async_sessionmaker[AsyncSession],
  context: TenantContext,
  batch_size: int = 100
) -> AsyncIterator[str]:
  async with session_factory() as session:
    repo = TaskRepository(session, context)
    yield format_csv_line(CSV_HEADER)
    async for batch in repo.stream_batches(batch_size):
      for line in iter_csv_rows(batch, include_header=False):
        yield line
