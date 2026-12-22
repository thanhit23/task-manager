
import logging
import uuid
import time
import os

from starlette.middleware.base import RequestResponseEndpoint
from fastapi import FastAPI, Request, Response

logger = logging.getLogger("app.request")

def register_middleware(app: FastAPI) -> None:
  @app.middleware("http")
  async def request_logging(req: Request, call_next: RequestResponseEndpoint) -> Response:
    request_id =  req.headers.get("X-Request-ID") or uuid.uuid4().hex
    req.state.request_id = request_id
    start = time.perf_counter()
    status_code = 500
    try:
      response = await call_next(req)
      status_code = response.status_code
      response.header["X-Request-ID"] = request_id
      return response

    finally:
      elapsed_ms = (time.perf_counter() - start) * 1000
      logger.info(
        "request_id=%s method=%s path=%s status=%s duration_ms=%.2f pid=%s tenant=%s",
        request_id,
        req.method,
        req.url.path,
        status_code,
        elapsed_ms,
        os.getpid(),
        getattr(req.state, "tenant_id", None)
      )
