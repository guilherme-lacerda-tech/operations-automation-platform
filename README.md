# Operations Automation Platform

Independent public portfolio project for **Python**, **backend automation**, **APIs**, **PostgreSQL**, **SQLAlchemy** and **Docker**.

This repository was created from scratch with a fictional domain and synthetic data. It does not contain corporate code, real data, private endpoints, credentials, logs or proprietary rules.

## Problem

Operational teams often need a backend that receives device events, evaluates generic automation rules and exposes alerts through an API.

## What It Demonstrates

- FastAPI REST endpoints.
- SQLAlchemy ORM models and relationships.
- PostgreSQL as the main runtime database.
- Repository and service layers.
- Docker Compose for app plus database.
- Synthetic seed data and basic API tests.

## Architecture

```mermaid
flowchart TB
    Client["API client"] --> API["FastAPI routes"]
    API --> Schemas["Pydantic schemas"]
    API --> Services["Automation service"]
    Services --> Repositories["Repositories"]
    Repositories --> Models["SQLAlchemy models"]
    Models --> Postgres["PostgreSQL"]
```

Entities are fictional: `Organization`, `Device`, `Event`, `AutomationRule` and `Alert`.

See [docs/architecture.md](docs/architecture.md) and [docs/adr/0002-fastapi-postgresql-sqlalchemy.md](docs/adr/0002-fastapi-postgresql-sqlalchemy.md).

## Stack

`Python` `FastAPI` `Pydantic` `SQLAlchemy` `PostgreSQL` `Docker Compose` `PyTest`

## Run With Docker

```powershell
copy .env.example .env
docker compose up --build
```

Then open:

- `GET http://localhost:8000/health`
- `GET http://localhost:8000/devices`
- `GET http://localhost:8000/events`
- `GET http://localhost:8000/alerts`

## Run Tests

```powershell
python -m pip install -e ".[dev]"
pytest
```

Tests use SQLite to keep feedback fast. The application runtime is configured for PostgreSQL through `DATABASE_URL`.

## Technical Decisions

- PostgreSQL is used because the flagship project now has relational entities and queryable state.
- SQLAlchemy keeps persistence explicit and testable without tying service code to a specific database connection.
- Docker Compose is used because the application depends on both the API process and PostgreSQL.
- `.env.example` contains only synthetic local values. Real secrets must stay out of Git.

## Roadmap

- Add migrations after the schema starts changing more frequently.
- Expand service tests after the PyTest study phase.
- Add background processing for asynchronous automation workflows.

## Security and Independence

See [SECURITY.md](SECURITY.md) and [DISCLAIMER.md](DISCLAIMER.md).
