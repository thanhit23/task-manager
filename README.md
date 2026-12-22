# Multi-tenant Task Management API

A learning project: an async REST API for managing tasks across multiple tenants (organizations), built with FastAPI, SQLAlchemy 2 (async) and PostgreSQL.

> **Status:** work in progress. The data model, migrations, tenant-scoped auth dependencies and error handling are in place. Task endpoints are not yet implemented.

> **Mock authentication:** the `X-User-ID` header is trusted as-is. Do not deploy this as is.

## Tech stack

- Python 3.13+, managed with [uv](https://docs.astral.sh/uv/)
- FastAPI + Uvicorn
- SQLAlchemy 2 (asyncio) + asyncpg
- Alembic for migrations
- Pydantic v2 / pydantic-settings for config and validation
- pytest, pytest-asyncio, httpx and ruff for development

## Project structure

```
app/
  main.py            # create_app() factory: logging, routers, exception handlers
  lifespan.py        # Per-worker startup/shutdown: engine, session factory, semaphore
  config.py          # Settings loaded from env / .env
  database.py        # Engine + session factory, get_session dependency, unit_of_work()
  dependencies.py    # Auth/tenant dependencies: CurrentUser, TenantCtx, AdminCtx
  exceptions.py      # AppError hierarchy + JSON error handlers
  models.py          # ORM models: User, Tenant, Membership, Task
  schemas.py         # Pydantic request/response schemas
  repositories/      # Data-access classes (TenantRepository)
  routers/           # API routers (health)
  services/          # Business logic (planned)
migrations/          # Alembic environment + versions
scripts/try_db.py    # Small demo of the session and unit-of-work rollback
tests/               # Test suite (planned)
compose.yml          # Local PostgreSQL 16
```

## Data model

| Table         | Purpose                                                                                       |
| ------------- | --------------------------------------------------------------------------------------------- |
| `users`       | Users. `email` is unique.                                                                     |
| `tenants`     | Organizations. `task_limit` (default 100, must be ≥ 0) caps how many tasks a tenant can have. |
| `memberships` | Links a user to a tenant with a role, `ADMIN` or `MEMBER`. Unique per (user, tenant).         |
| `tasks`       | Tenant-scoped tasks with a status of `TODO`, `IN_PROGRESS` or `DONE`.                         |

A composite foreign key `(created_by, tenant_id) → memberships(user_id, tenant_id)` means a task can only be created by a member of the same tenant. Tasks are indexed on `(tenant_id, created_at)` and `(tenant_id, status)`.

## Getting started

### 1. Prerequisites

- Python 3.13+
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Docker, or an existing PostgreSQL server

### 2. Install dependencies

```bash
uv sync
```

### 3. Configure the environment

```bash
cp .env.example .env
```

| Variable                     | Default                                                                | Description                                    |
| ---------------------------- | ---------------------------------------------------------------------- | ---------------------------------------------- |
| `DATABASE_URL`               | `postgresql+asyncpg://taskapp:taskapp@localhost:5432/task_manager`      | Main database                                  |
| `TEST_DATABASE_URL`          | `postgresql+asyncpg://taskapp:taskapp@localhost:5432/task_manager_test` | Test database                                  |
| `DB_POOL_SIZE`               | `5`                                                                    | SQLAlchemy connection pool size                |
| `DB_MAX_OVERFLOW`            | `10`                                                                   | Extra connections allowed beyond the pool      |
| `DB_POOL_TIMEOUT`            | `30`                                                                   | Seconds to wait for a pooled connection        |
| `DB_POOL_PRE_PING`           | `true`                                                                 | Check connections before use                   |
| `DB_ECHO`                    | `false`                                                                | Log SQL statements                             |
| `STATISTICS_TIMEOUT_SECONDS` | `5`                                                                    | Timeout for statistics queries                 |
| `STATISTICS_MAX_CONCURRENCY` | `2`                                                                    | Max concurrent statistics queries per worker   |
| `EXPORT_BATCH_SIZE`          | `100`                                                                  | Batch size for exports                         |
| `LOG_LEVEL`                  | `INFO`                                                                 | Logging level                                  |

### 4. Start PostgreSQL

```bash
docker compose up -d
```

This starts PostgreSQL 16 on `localhost:5432` with user/password `taskapp` and creates the `task_manager` database. The compose file also mounts `scripts/init-test-db.sql` to create `task_manager_test`.

### 5. Run migrations

```bash
uv run alembic upgrade head
```

Alembic takes the database URL from, in order: `-x db_url=...`, `sqlalchemy.url` in `alembic.ini`, then `DATABASE_URL`. For example, to migrate the test database:

```bash
uv run alembic -x db_url=postgresql+asyncpg://taskapp:taskapp@localhost:5432/task_manager_test upgrade head
```

To create a new migration after you change the models:

```bash
uv run alembic revision --autogenerate -m "describe change"
```

### 6. Run the API

```bash
uv run uvicorn app.main:app --reload
```

- API: http://localhost:8000
- Interactive docs (Swagger UI): http://localhost:8000/docs

## Using the API

### Authentication and tenant headers

| Header        | Required for             | Meaning                                                            |
| ------------- | ------------------------ | ------------------------------------------------------------------ |
| `X-User-ID`   | Authenticated endpoints  | ID of an existing user (mock auth, trusted as-is)                  |
| `X-Tenant-ID` | Tenant-scoped endpoints  | Tenant to act in. The user must be a member of it.                 |

Admin-only endpoints also require the user's membership role to be `ADMIN`.

### Endpoints

| Method | Path      | Description  |
| ------ | --------- | ------------ |
| GET    | `/health` | Health check |

### Error format

Every error returns the same JSON shape:

```json
{
  "error_code": "TENANT_ACCESS_DENIED",
  "message": "User is not a member of this tenant",
  "request_id": null
}
```

| Status | `error_code`            | When                                       |
| ------ | ----------------------- | ------------------------------------------ |
| 401    | `AUTHENTICATION_FAILED` | `X-User-ID` is missing, invalid or unknown |
| 403    | `TENANT_ACCESS_DENIED`  | The user is not a member of the tenant     |
| 403    | `INSUFFICIENT_ROLE`     | The action requires `ADMIN`                |
| 404    | `TASK_NOT_FOUND`        | The task does not exist in this tenant     |
| 409    | `TASK_QUOTA_EXCEEDED`   | The tenant has reached its `task_limit`    |
| 422    | `VALIDATION_ERROR`      | Invalid request, with a `details` list     |
| 504    | `STATISTICS_TIMEOUT`    | A statistics query timed out               |
| 500    | `INTERNAL_ERROR`        | Unhandled error                            |

## Development

```bash
uv run ruff check .        # lint
uv run ruff format .       # format
uv run pytest              # tests
uv run python -m scripts.try_db   # demo: unit_of_work rolls back on error
```
