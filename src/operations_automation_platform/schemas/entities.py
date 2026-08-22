from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class OrganizationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class DeviceCreate(BaseModel):
    external_id: str = Field(min_length=3, max_length=40)
    name: str = Field(min_length=3, max_length=120)
    device_type: str = Field(min_length=3, max_length=60)
    organization_id: int = 1
    status: str = "active"


class DeviceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    external_id: str
    name: str
    device_type: str
    status: str
    organization: OrganizationRead


class EventCreate(BaseModel):
    event_id: str = Field(min_length=3, max_length=60)
    device_id: int
    category: str = Field(min_length=3, max_length=60)
    status: str = Field(min_length=2, max_length=40)
    battery_level: int = Field(ge=0, le=100)
    signal_level: int = Field(ge=0, le=100)
    occurred_at: datetime | None = None


class EventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: str
    device_id: int
    category: str
    status: str
    battery_level: int
    signal_level: int
    occurred_at: datetime


class AlertRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    device_id: int
    event_id: int
    rule_id: int
    severity: str
    summary: str
    status: str
    created_at: datetime


class AuditRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    actor_role: str
    action: str
    entity_type: str
    entity_id: str
    outcome: str
    message: str
    created_at: datetime


class MetricsRead(BaseModel):
    organizations: int
    devices: int
    events: int
    automation_rules: int
    alerts: int
    open_alerts: int
    audit_logs: int
