# Operations Automation Platform

[![CI](https://github.com/guilherme-lacerda-tech/operations-automation-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/guilherme-lacerda-tech/operations-automation-platform/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
[![Release](https://img.shields.io/github/v/release/guilherme-lacerda-tech/operations-automation-platform)](https://github.com/guilherme-lacerda-tech/operations-automation-platform/releases)
[![License](https://img.shields.io/github/license/guilherme-lacerda-tech/operations-automation-platform)](LICENSE)

Backend automation API built with Python, FastAPI, PostgreSQL and SQLAlchemy using a fully synthetic operations domain.

## Why / Problem

Operations tooling often needs to receive device events, persist them, evaluate generic automation rules and expose alerts through a clear API. This project demonstrates that backend shape without using real company systems or data.

## Features

- REST API with `/health`, `/ready`, `/readiness`, `/metrics`, `/devices`, `/events`, `/alerts` and `/audit`.
- SQLAlchemy models for `Organization`, `Device`, `Event`, `AutomationRule` and `Alert`.
- Repository and service layers.
- Synthetic seed data.
- PostgreSQL runtime through Docker Compose.
- Alembic migrations for the initial schema plus audit/index evolution.
- Synthetic RBAC roles: `viewer`, `operator` and `admin`.
- Audit trail and structured JSON logs for state-changing operations.
- Database-backed uniqueness, check constraints and indexes for consistency.
- PyTest coverage for API behavior, persistence flow, RBAC, duplicate-safe writes, migrations and the legacy JSONL demo.

## Architecture

```mermaid
flowchart TB
    Client["Client"] --> API["FastAPI routes"]
    API --> Schemas["Pydantic schemas"]
    API --> Service["Automation service"]
    Service --> Repo["Repositories"]
    Repo --> ORM["SQLAlchemy models"]
    ORM --> DB["PostgreSQL"]
```

Automation flow:

```mermaid
flowchart LR
    Event["Synthetic event"] --> Service["Rule evaluation"]
    Service --> Match["Matching AutomationRule"]
    Match --> Alert["Generated Alert"]
```

See [docs/architecture.md](docs/architecture.md).

## Tech Stack

Current: `Python` `FastAPI` `Pydantic` `SQLAlchemy` `PostgreSQL` `Alembic` `Docker Compose` `PyTest` `Ruff`

Planned: background jobs and OpenTelemetry only if they add clear portfolio value.

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest
```

On Windows PowerShell, activate the virtualenv with `.venv\Scripts\Activate.ps1`.

## Docker

```bash
cp .env.example .env
docker compose up --build
```

Then open `http://localhost:8000/docs` for the FastAPI documentation.

Docker Compose binds the app and database ports to `127.0.0.1` for local-only access.

Local validation on 2026-08-22:

- WSL2 and Docker Desktop engine: OK.
- Docker: 29.7.2.
- Docker Compose: v5.4.0.
- PostgreSQL image: `postgres:16-alpine`.
- PostgreSQL server: 16.15.
- `/health`, `/ready` and `/metrics`: OK against the Compose stack.
- Audit trail and structured JSON audit logs: OK against the Compose stack.

## Tests

```bash
python -m pytest --cov --cov-report=term-missing
python -m ruff check .
python -m alembic -c alembic.ini upgrade head
```

PostgreSQL integration tests are opt-in so the fast default test loop can still run without Docker:

```powershell
$env:POSTGRES_TEST_DATABASE_URL = "postgresql+psycopg://operations:operations@127.0.0.1:5432/postgres"
python -m pytest tests\test_postgres_integration.py -q
```

The PostgreSQL integration suite fails immediately if the configured database URL is not PostgreSQL. It validates connection, Alembic fresh install, upgrade from the previous schema, tables, foreign keys, unique constraints, check constraints, indexes, transactions, duplicate-safe concurrency, RBAC, 401/403 behavior, audit trail, health/readiness/metrics and structured logs.

Latest local quality gate on 2026-08-22:

- `python -m ruff check .`: OK.
- `python -m pytest --cov --cov-report=term-missing`: 15 passed.
- Coverage: 96.73%.

## RBAC

The API uses a deliberately small synthetic authorization model through the `X-Role` header:

- `viewer`: read devices, events and alerts.
- `operator`: read plus create events.
- `admin`: full synthetic operations access, including device creation and audit trail.

This is not a production IAM system. It exists to demonstrate secure defaults, 401/403 behavior, auditability and role boundaries in a clean-room backend.

## Examples

Create an event that triggers alerts:

```http
POST /events
{
  "event_id": "EVT-DEMO-001",
  "device_id": 2,
  "category": "sensor_warning",
  "status": "degraded",
  "battery_level": 20,
  "signal_level": 31
}
```

Expected result: the automation service creates warning alerts for low battery and weak signal.

Authenticated example:

```bash
curl -H "X-Role: operator" \
  -H "Content-Type: application/json" \
  -d '{"event_id":"EVT-DEMO-001","device_id":2,"category":"sensor_warning","status":"degraded","battery_level":20,"signal_level":31}' \
  http://127.0.0.1:8000/events
```

## Project Structure

- `src/operations_automation_platform/api`: FastAPI app and routes.
- `src/operations_automation_platform/models`: SQLAlchemy entities.
- `src/operations_automation_platform/repositories`: database access layer.
- `src/operations_automation_platform/services`: rule evaluation behavior.
- `migrations`: Alembic setup and schema migrations.
- `tests`: API and behavior tests.

## Engineering Decisions

- PostgreSQL is used because the flagship project has relational state and API workflows.
- SQLite is used only inside fast feedback tests; PostgreSQL integration tests validate the real relational runtime.
- Alembic is present only here because schema evolution is meaningful for the flagship backend.
- Uniqueness is enforced by the database for logical identifiers such as `devices.external_id` and `events.event_id`; the API catches conflicts and returns `409`.
- Check constraints are used only for bounded operational values such as battery/signal range, alert status and severity. They are intentionally narrow to avoid encoding arbitrary business assumptions.
- The duplicate creation test relies on database constraints and transactions, not a Python global lock.
- The Alembic revision identifiers are kept within PostgreSQL's default `alembic_version.version_num` limit and are covered by the PostgreSQL migration tests.
- `.env.example` contains synthetic local values only.

See [docs/adr/0002-fastapi-postgresql-sqlalchemy.md](docs/adr/0002-fastapi-postgresql-sqlalchemy.md).

## Roadmap

See [ROADMAP.md](ROADMAP.md).

## Security

This is an independent public portfolio project. It uses fictional entities and synthetic data only. No employer code, real logs, private endpoints, credentials or proprietary rules are included.
