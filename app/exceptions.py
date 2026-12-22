
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
import logging

logger = logging.getLogger(__name__)

class AppError(Exception):
  status_code: int = 500
  error_code: str = "INTERNAL_ERROR"
  message: str = "An unexpected error occurred."
  request_id: str | None = None
  
  def __init__(self, message: str | None = None):
    self.message = message or self.message
    super().__init__(self.message)

class AuthenticationFailed(AppError):
  status_code = 401
  error_code = "AUTHENTICATION_FAILED"
  message = "Missing or invalid X-User-ID header"


class TenantAccessDenied(AppError):
  status_code = 403
  error_code = "TENANT_ACCESS_DENIED"
  message = "User is not a member of this tenant"


class InsufficientRole(AppError):
  status_code = 403
  error_code = "INSUFFICIENT_ROLE"
  message = "This action requires the ADMIN role"


class TaskNotFound(AppError):
  status_code = 404
  error_code = "TASK_NOT_FOUND"
  message = "Task not found"


class TaskQuotaExceeded(AppError):
  status_code = 409
  error_code = "TASK_QUOTA_EXCEEDED"
  message = "Tenant task limit reached"


class StatisticsTimeout(AppError):
  status_code = 504
  error_code = "STATISTICS_TIMEOUT"
  message = "Statistics query timed out"

def _error(
  status_code: int,
  error_code: str,
  message: str,
  request: Request,
  **extra: object
) -> JSONResponse:
  request_id = getattr(request.state, "request_id", None)
  body = {"error_code": error_code, "message": message, "request_id": request_id, **extra}
  return JSONResponse(status_code=status_code, content=body)


def register_exception_handlers(app: FastAPI) -> None:
  @app.exception_handler(AppError)
  async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
    return _error(exc.status_code, exc.error_code, exc.message, request)

  @app.exception_handler(RequestValidationError)
  async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    details = [{"loc": list(e["loc"]), "msg": e["msg"], "type": e["type"]} for e in exc.errors()]
    return _error(422, "VALIDATION_ERROR", "Request validation failed", request, details=details)

  @app.exception_handler(StarletteHTTPException)
  async def handle_http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    return _error(exc.status_code, "HTTP_ERROR", str(exc.detail), request)

  @app.exception_handler(Exception)
  async def handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error")
    return _error(500, "INTERNAL_ERROR", "Internal server error", request)
