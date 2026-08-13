from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..models.entities import Alert


class AlertRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list(self) -> list[Alert]:
        statement = (
            select(Alert)
            .options(selectinload(Alert.device), selectinload(Alert.rule), selectinload(Alert.event))
            .order_by(Alert.created_at.desc(), Alert.id.desc())
        )
        return list(self.session.scalars(statement))
