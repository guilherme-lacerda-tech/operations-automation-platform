# Operations Automation Platform

[![CI](https://github.com/guilherme-lacerda-tech/operations-automation-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/guilherme-lacerda-tech/operations-automation-platform/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
[![Release](https://img.shields.io/github/v/release/guilherme-lacerda-tech/operations-automation-platform)](https://github.com/guilherme-lacerda-tech/operations-automation-platform/releases)
[![License](https://img.shields.io/github/license/guilherme-lacerda-tech/operations-automation-platform)](LICENSE)

Backend automation API built with Python, FastAPI, PostgreSQL and SQLAlchemy using a fully synthetic operations domain.

## Why / Problem

Operations tooling often needs to receive device events, persist them, evaluate generic automation rules and expose alerts through a clear API. This project demonstrates that backend shape without using real company systems or data.

## Features

- REST API with `/health`, `/ready`, `/devices`, `/events` and `/alerts`.
- SQLAlchemy models for `Organization`, `Device`, `Event`, `AutomationRule` and `Alert`.
- Repository and service layers.
- Synthetic seed data.
- PostgreSQL runtime through Docker Compose.
- Alembic migration scaffold and initial schema migration.
- PyTest coverage for API behavior, persistence flow and the legacy JSONL demo.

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

Planned: background jobs, migrations workflow refinement, broader service tests and CI maturity.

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

Docker Compose binds the app and database ports to `127.0.0.1` for local-only access. Docker runtime validation requires a local Docker CLI. In this workspace the Docker CLI was unavailable, so the Compose configuration was reviewed and the Python test/demo validation was executed separately.

## Tests

```bash
python -m pytest --cov --cov-report=term-missing
python -m ruff check .
```

Coverage has a realistic threshold configured in `pyproject.toml`.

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

## Project Structure

- `src/operations_automation_platform/api`: FastAPI app and routes.
- `src/operations_automation_platform/models`: SQLAlchemy entities.
- `src/operations_automation_platform/repositories`: database access layer.
- `src/operations_automation_platform/services`: rule evaluation behavior.
- `migrations`: Alembic setup and initial schema migration.
- `tests`: API and behavior tests.

## Engineering Decisions

- PostgreSQL is used because the flagship project has relational state and API workflows.
- SQLite is used only inside tests for fast feedback.
- Alembic is present only here because schema evolution is meaningful for the flagship backend.
- `.env.example` contains synthetic local values only.

See [docs/adr/0002-fastapi-postgresql-sqlalchemy.md](docs/adr/0002-fastapi-postgresql-sqlalchemy.md).

## Roadmap

See [ROADMAP.md](ROADMAP.md).

## Security

This is an independent public portfolio project. It uses fictional entities and synthetic data only. No employer code, real logs, private endpoints, credentials or proprietary rules are included.
