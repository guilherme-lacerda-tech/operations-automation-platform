from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy.orm import Session, sessionmaker

from ..core.database import Base, SessionLocal, create_engine_for_url, engine, get_session
from ..core.logging import configure_logging
from ..core.seed import seed_database
from .routes import router


def create_app(database_url: str | None = None) -> FastAPI:
    configure_logging()
    lifespan = None
    if database_url is None:
        @asynccontextmanager
        async def default_lifespan(_: FastAPI) -> AsyncIterator[None]:
            Base.metadata.create_all(bind=engine)
            seed_database(SessionLocal)
            yield

        lifespan = default_lifespan

    app = FastAPI(
        title="Operations Automation Platform",
        description="Synthetic backend portfolio API for operational automation patterns.",
        version="0.4.0",
        lifespan=lifespan,
    )

    if database_url:
        local_engine = create_engine_for_url(database_url)
        local_session_factory = sessionmaker(bind=local_engine, autoflush=False, expire_on_commit=False)
        Base.metadata.create_all(bind=local_engine)
        seed_database(local_session_factory)

        def override_session() -> Iterator[Session]:
            with local_session_factory() as session:
                yield session

        app.dependency_overrides[get_session] = override_session
    app.include_router(router)
    return app


app = create_app()
