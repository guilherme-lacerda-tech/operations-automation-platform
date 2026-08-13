from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..models.entities import Device
from ..schemas.entities import DeviceCreate


class DeviceRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list(self) -> list[Device]:
        statement = select(Device).options(selectinload(Device.organization)).order_by(Device.external_id)
        return list(self.session.scalars(statement))

    def get(self, device_id: int) -> Device | None:
        return self.session.get(Device, device_id)

    def get_by_external_id(self, external_id: str) -> Device | None:
        statement = select(Device).where(Device.external_id == external_id)
        return self.session.scalar(statement)

    def create(self, payload: DeviceCreate) -> Device:
        device = Device(**payload.model_dump())
        self.session.add(device)
        self.session.flush()
        return device
