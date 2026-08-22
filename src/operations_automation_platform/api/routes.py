from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..core.database import get_session
from ..models.entities import Alert, AuditLog, AutomationRule, Device, Event, Organization
from ..repositories.alerts import AlertRepository
from ..repositories.devices import DeviceRepository
from ..repositories.events import EventRepository
from ..schemas.entities import AlertRead, AuditRead, DeviceCreate, DeviceRead, EventCreate, EventRead, MetricsRead
from ..services.audit import record_audit
from ..services.automation import AutomationService
from .security import Role, require_roles


router = APIRouter()
read_access = require_roles(Role.VIEWER, Role.OPERATOR, Role.ADMIN)
operate_access = require_roles(Role.OPERATOR, Role.ADMIN)
admin_access = require_roles(Role.ADMIN)


@router.get("/health", summary="Check application health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready", summary="Check database readiness", tags=["system"])
def ready(session: Session = Depends(get_session)) -> dict[str, str]:
    session.execute(text("select 1"))
    return {"status": "ready"}


@router.get("/readiness", summary="Alias for database readiness", tags=["system"])
def readiness(session: Session = Depends(get_session)) -> dict[str, str]:
    return ready(session)


@router.get("/metrics", response_model=MetricsRead, summary="Expose synthetic platform counters", tags=["system"])
def metrics(session: Session = Depends(get_session)) -> MetricsRead:
    return MetricsRead(
        organizations=session.scalar(select(func.count(Organization.id))) or 0,
        devices=session.scalar(select(func.count(Device.id))) or 0,
        events=session.scalar(select(func.count(Event.id))) or 0,
        automation_rules=session.scalar(select(func.count(AutomationRule.id))) or 0,
        alerts=session.scalar(select(func.count(Alert.id))) or 0,
        open_alerts=session.scalar(select(func.count(Alert.id)).where(Alert.status == "open")) or 0,
        audit_logs=session.scalar(select(func.count(AuditLog.id))) or 0,
    )


@router.get("/devices", response_model=list[DeviceRead], summary="List synthetic devices", tags=["devices"])
def list_devices(
    session: Session = Depends(get_session),
    _: Role = Depends(read_access),
) -> list:
    return DeviceRepository(session).list()


@router.get(
    "/devices/{device_id}",
    response_model=DeviceRead,
    summary="Get a synthetic device by internal id",
    tags=["devices"],
    responses={404: {"description": "Device not found"}},
)
def get_device(
    device_id: int,
    session: Session = Depends(get_session),
    _: Role = Depends(read_access),
):
    device = DeviceRepository(session).get(device_id)
    if device is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="device not found")
    return device


@router.post(
    "/devices",
    response_model=DeviceRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a synthetic device",
    tags=["devices"],
    responses={409: {"description": "External id already exists"}},
)
def create_device(
    payload: DeviceCreate,
    session: Session = Depends(get_session),
    role: Role = Depends(admin_access),
):
    repository = DeviceRepository(session)
    if repository.get_by_external_id(payload.external_id):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="external_id already exists")
    try:
        device = repository.create(payload)
        record_audit(
            session,
            actor_role=role,
            action="device_created",
            entity_type="device",
            entity_id=payload.external_id,
            outcome="success",
            message=f"Device {payload.external_id} created.",
        )
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="external_id already exists") from exc
    session.refresh(device)
    return device


@router.get("/events", response_model=list[EventRead], summary="List synthetic events", tags=["events"])
def list_events(
    session: Session = Depends(get_session),
    _: Role = Depends(read_access),
) -> list:
    return EventRepository(session).list()


@router.post(
    "/events",
    response_model=EventRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a synthetic event and evaluate automation rules",
    tags=["events"],
    responses={404: {"description": "Device not found"}, 409: {"description": "Event id already exists"}},
)
def create_event(
    payload: EventCreate,
    session: Session = Depends(get_session),
    role: Role = Depends(operate_access),
):
    event_repository = EventRepository(session)
    device = DeviceRepository(session).get(payload.device_id)
    if device is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="device not found")
    try:
        event = event_repository.create(payload)
        alerts = AutomationService(session).evaluate(event)
        record_audit(
            session,
            actor_role=role,
            action="event_created",
            entity_type="event",
            entity_id=payload.event_id,
            outcome="success",
            message=f"Event {payload.event_id} persisted and evaluated.",
        )
        for alert in alerts:
            record_audit(
                session,
                actor_role=role,
                action="alert_created",
                entity_type="alert",
                entity_id=alert.id,
                outcome="success",
                message=f"Alert {alert.id} created from event {payload.event_id}.",
            )
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="event_id already exists") from exc
    session.refresh(event)
    return event


@router.get("/alerts", response_model=list[AlertRead], summary="List generated alerts", tags=["alerts"])
def list_alerts(
    session: Session = Depends(get_session),
    _: Role = Depends(read_access),
) -> list:
    return AlertRepository(session).list()


@router.get("/audit", response_model=list[AuditRead], summary="List synthetic audit trail", tags=["audit"])
def list_audit(
    session: Session = Depends(get_session),
    _: Role = Depends(admin_access),
) -> list[AuditLog]:
    statement = select(AuditLog).order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
    return list(session.scalars(statement))
