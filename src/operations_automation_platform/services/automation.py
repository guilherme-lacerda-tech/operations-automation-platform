from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models.entities import Alert, AutomationRule, Event


class AutomationService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def evaluate(self, event: Event) -> list[Alert]:
        rules = self.session.scalars(
            select(AutomationRule).where(
                AutomationRule.organization_id == event.device.organization_id,
                AutomationRule.enabled.is_(True),
            )
        )
        alerts: list[Alert] = []
        for rule in rules:
            if self._matches(rule, event):
                alert = Alert(
                    organization_id=event.device.organization_id,
                    device_id=event.device_id,
                    event_id=event.id,
                    rule_id=rule.id,
                    severity=rule.severity,
                    summary=f"{rule.name} matched for {event.event_id}.",
                )
                self.session.add(alert)
                alerts.append(alert)
        self.session.flush()
        return alerts

    @staticmethod
    def _matches(rule: AutomationRule, event: Event) -> bool:
        if rule.category and rule.category != event.category:
            return False
        if rule.status and rule.status != event.status:
            return False
        if rule.min_battery_level is not None and event.battery_level >= rule.min_battery_level:
            return False
        if rule.min_signal_level is not None and event.signal_level >= rule.min_signal_level:
            return False
        return True
