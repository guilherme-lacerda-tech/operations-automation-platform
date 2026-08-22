from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Organization(Base):
    __tablename__ = "organizations"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)

    devices: Mapped[list[Device]] = relationship(back_populates="organization", cascade="all, delete-orphan")
    rules: Mapped[list[AutomationRule]] = relationship(back_populates="organization", cascade="all, delete-orphan")
    alerts: Mapped[list[Alert]] = relationship(back_populates="organization", cascade="all, delete-orphan")


class Device(Base):
    __tablename__ = "devices"
    __table_args__ = (
        CheckConstraint(
            "status in ('active', 'inactive', 'maintenance')",
            name="ck_devices_status_known",
        ),
        Index("ix_devices_organization_status", "organization_id", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    external_id: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    device_type: Mapped[str] = mapped_column(String(60), nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="active", nullable=False)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), nullable=False)

    organization: Mapped[Organization] = relationship(back_populates="devices")
    events: Mapped[list[Event]] = relationship(back_populates="device", cascade="all, delete-orphan")
    alerts: Mapped[list[Alert]] = relationship(back_populates="device")


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (
        CheckConstraint("battery_level between 0 and 100", name="ck_events_battery_level_range"),
        CheckConstraint("signal_level between 0 and 100", name="ck_events_signal_level_range"),
        Index("ix_events_device_occurred_at", "device_id", "occurred_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id"), nullable=False)
    category: Mapped[str] = mapped_column(String(60), nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False)
    battery_level: Mapped[int] = mapped_column(Integer, nullable=False)
    signal_level: Mapped[int] = mapped_column(Integer, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    device: Mapped[Device] = relationship(back_populates="events")
    alerts: Mapped[list[Alert]] = relationship(back_populates="event")


class AutomationRule(Base):
    __tablename__ = "automation_rules"
    __table_args__ = (
        CheckConstraint(
            "severity in ('info', 'warning', 'critical')",
            name="ck_automation_rules_severity_known",
        ),
        CheckConstraint(
            "min_battery_level is null or min_battery_level between 0 and 100",
            name="ck_automation_rules_min_battery_range",
        ),
        CheckConstraint(
            "min_signal_level is null or min_signal_level between 0 and 100",
            name="ck_automation_rules_min_signal_range",
        ),
        UniqueConstraint("organization_id", "name", name="uq_automation_rules_org_name"),
        Index("ix_automation_rules_org_enabled", "organization_id", "enabled"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str | None] = mapped_column(String(60))
    status: Mapped[str | None] = mapped_column(String(40))
    min_battery_level: Mapped[int | None] = mapped_column(Integer)
    min_signal_level: Mapped[int | None] = mapped_column(Integer)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    organization: Mapped[Organization] = relationship(back_populates="rules")
    alerts: Mapped[list[Alert]] = relationship(back_populates="rule")


class Alert(Base):
    __tablename__ = "alerts"
    __table_args__ = (
        CheckConstraint(
            "severity in ('info', 'warning', 'critical')",
            name="ck_alerts_severity_known",
        ),
        CheckConstraint("status in ('open', 'closed')", name="ck_alerts_status_known"),
        UniqueConstraint("event_id", "rule_id", name="uq_alerts_event_rule"),
        Index("ix_alerts_org_status_created", "organization_id", "status", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id"), nullable=False)
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id"), nullable=False)
    rule_id: Mapped[int] = mapped_column(ForeignKey("automation_rules.id"), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="open", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    organization: Mapped[Organization] = relationship(back_populates="alerts")
    device: Mapped[Device] = relationship(back_populates="alerts")
    event: Mapped[Event] = relationship(back_populates="alerts")
    rule: Mapped[AutomationRule] = relationship(back_populates="alerts")


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("ix_audit_logs_created_at", "created_at"),
        Index("ix_audit_logs_actor_action", "actor_role", "action"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    actor_role: Mapped[str] = mapped_column(String(20), nullable=False)
    action: Mapped[str] = mapped_column(String(60), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(40), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(80), nullable=False)
    outcome: Mapped[str] = mapped_column(String(20), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
