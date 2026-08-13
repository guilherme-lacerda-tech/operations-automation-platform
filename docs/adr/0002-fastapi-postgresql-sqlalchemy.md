# ADR 0002: FastAPI, PostgreSQL, SQLAlchemy and Docker Compose

## Status

Accepted for v0.2.0.

## Context

The project is becoming the main backend portfolio project. It needs a realistic API boundary, relational persistence and a repeatable local runtime without using any real corporate domain.

## Decision

Use FastAPI for the HTTP API, PostgreSQL as the main database, SQLAlchemy as the ORM and Docker Compose to run the application plus database together.

## Consequences

- The project now demonstrates API design, relational modeling, repositories and services.
- Tests can still run on SQLite for speed while the default local environment uses PostgreSQL.
- Configuration is provided through environment variables and `.env.example` contains only synthetic values.
