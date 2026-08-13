from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..core.database import get_session
from ..repositories.alerts import AlertRepository
from ..repositories.devices import DeviceRepository
from ..repositories.events import EventRepository
from ..schemas.entities import AlertRead, DeviceCreate, DeviceRead, EventCreate, EventRead
from ..services.automation import AutomationService


router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/devices", response_model=list[DeviceRead])
def list_devices(session: Session = Depends(get_session)) -> list:
    return DeviceRepository(session).list()


@router.get("/devices/{device_id}", response_model=DeviceRead)
def get_device(device_id: int, session: Session = Depends(get_session)):
    device = DeviceRepository(session).get(device_id)
    if device is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="device not found")
    return device


@router.post("/devices", response_model=DeviceRead, status_code=status.HTTP_201_CREATED)
def create_device(payload: DeviceCreate, session: Session = Depends(get_session)):
    repository = DeviceRepository(session)
    if repository.get_by_external_id(payload.external_id):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="external_id already exists")
    device = repository.create(payload)
    session.commit()
    session.refresh(device)
    return device


@router.get("/events", response_model=list[EventRead])
def list_events(session: Session = Depends(get_session)) -> list:
    return EventRepository(session).list()


@router.post("/events", response_model=EventRead, status_code=status.HTTP_201_CREATED)
def create_event(payload: EventCreate, session: Session = Depends(get_session)):
    event_repository = EventRepository(session)
    device = DeviceRepository(session).get(payload.device_id)
    if device is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="device not found")
    event = event_repository.create(payload)
    AutomationService(session).evaluate(event)
    session.commit()
    session.refresh(event)
    return event


@router.get("/alerts", response_model=list[AlertRead])
def list_alerts(session: Session = Depends(get_session)) -> list:
    return AlertRepository(session).list()
