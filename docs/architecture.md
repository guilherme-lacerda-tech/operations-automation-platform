# Architecture

## Design Goal

Provide a safe backend foundation for a fictional operations automation platform using synthetic organizations, devices, events, rules and alerts.

## Layers

```mermaid
flowchart TB
    Client["API client"] --> API["FastAPI routes"]
    API --> Schemas["Pydantic schemas"]
    API --> Services["Automation services"]
    Services --> Repositories["Repository layer"]
    Repositories --> ORM["SQLAlchemy models"]
    ORM --> DB["PostgreSQL"]
```

## Domain Model

```mermaid
erDiagram
    ORGANIZATION ||--o{ DEVICE : owns
    ORGANIZATION ||--o{ AUTOMATION_RULE : configures
    DEVICE ||--o{ EVENT : emits
    EVENT ||--o{ ALERT : produces
    AUTOMATION_RULE ||--o{ ALERT : triggers
```

## Boundaries

- All entities and sample records are fictional.
- PostgreSQL is the main runtime database.
- SQLite is used only for fast local tests.
- Secrets stay outside the repository through environment variables.
- The older JSONL demo remains as a lightweight compatibility example.
