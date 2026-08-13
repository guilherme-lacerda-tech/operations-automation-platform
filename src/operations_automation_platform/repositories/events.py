from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..models.entities import Event
from ..schemas.entities import EventCreate


class EventRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list(self) -> list[Event]:
        statement = (
            select(Event)
            .options(selectinload(Event.device), selectinload(Event.alerts))
            .order_by(Event.occurred_at.desc(), Event.id.desc())
        )
        return list(self.session.scalars(statement))

    def create(self, payload: EventCreate) -> Event:
        event = Event(**payload.model_dump(exclude_none=True))
        self.session.add(event)
        self.session.flush()
        return event
