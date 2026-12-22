import inspect
import functools
import time
import logging

from typing import Any, cast
from collections.abc import Callable, Awaitable

logger = logging.getLogger("app.timing")

def log_execution_time[**P, R](func: Callable[P, R]) -> Callable[P, R]:
  if inspect.iscoroutinefunction(func):
    async_func = cast(Callable[P, Awaitable[Any]], func)

    @functools.wraps(func)
    async def async_wrapper(*args: P.args, **kwargs: P.kwargs) -> Any:
      start = time.perf_counter()
      outcome = "error"
      try:
        result = await async_func(*args, **kwargs)
        outcome = "ok"
        return result
      finally:
        ms = (time.perf_counter() - start) * 1000
        logger.info("%s finished (%s) in %.2f ms", func.__qualname__, outcome, ms) 

    return cast(Callable[P, R], async_wrapper)   

  @functools.wraps(func)
  def sync_wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
    start = time.perf_counter()
    outcome = "error"
    try:
      result = func(*args, **kwargs)
      outcome = "ok"
      return result
    finally:
      ms = (time.perf_counter() - start) * 1000
      logger.info("%s finished (%s) in %.2f ms", func.__qualname__, outcome, ms)

  return sync_wrapper
  