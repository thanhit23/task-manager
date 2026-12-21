from app.models import User
import asyncio

from sqlalchemy import func, select

from app.database import build_engine, build_session_factory, unit_of_work
from app.config import get_settings

async def main() -> None:
  engine = build_engine(get_settings(), None)
  print("Before:", engine.pool.status())
  factory = build_session_factory(engine)
  async with factory() as session:
    print("users:", await session.scalar(select(func.count()).select_from(User)))
    try:
      async with unit_of_work(session):
        session.add(User(name="Ging", email="ging@gmail.com"))
        await session.flush()
        raise RuntimeError("BOOM")
    except RuntimeError:
      pass
    print("user after rollback:", await session.scalar(select(func.count()).select_from(User)))
  print("after:", engine.pool.status())
  await engine.dispose()


asyncio.run(main())
