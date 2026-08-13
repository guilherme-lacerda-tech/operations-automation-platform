from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models.entities import AutomationRule, Device, Event, Organization


def seed_database(session_factory) -> None:
    with session_factory() as session:
        existing = session.scalar(select(func.count(Organization.id)))
        if existing:
            return

        organization = Organization(name="Synthetic Operations Lab")
        session.add(organization)
        session.flush()

        devices = [
            Device(
                external_id="LAB-001",
                name="North bench sensor",
                device_type="sensor",
                status="active",
                organization_id=organization.id,
            ),
            Device(
                external_id="LAB-002",
                name="West bench gateway",
                device_type="gateway",
                status="active",
                organization_id=organization.id,
            ),
            Device(
                external_id="LAB-003",
                name="South bench power monitor",
                device_type="power-monitor",
                status="active",
                organization_id=organization.id,
            ),
        ]
        session.add_all(devices)
        session.flush()

        session.add_all(
            [
                AutomationRule(
                    organization_id=organization.id,
                    name="Offline device",
                    category="communication_error",
                    status="offline",
                    severity="critical",
                ),
                AutomationRule(
                    organization_id=organization.id,
                    name="Low battery",
                    min_battery_level=30,
                    severity="warning",
                ),
                AutomationRule(
                    organization_id=organization.id,
                    name="Weak signal",
                    min_signal_level=35,
                    severity="warning",
                ),
            ]
        )

        session.add(
            Event(
                event_id="EVT-BOOT-001",
                device_id=devices[0].id,
                category="heartbeat",
                status="online",
                battery_level=86,
                signal_level=78,
            )
        )
        session.commit()
