from __future__ import annotations

import logging

from sqlalchemy.orm import Session

from ..api.security import Role
from ..models.entities import AuditLog

logger = logging.getLogger("operations_automation_platform.audit")


def record_audit(
    session: Session,
    *,
    actor_role: Role,
    action: str,
    entity_type: str,
    entity_id: str | int,
    outcome: str,
    message: str,
) -> AuditLog:
    entry = AuditLog(
        actor_role=actor_role.value,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        outcome=outcome,
        message=message,
    )
    session.add(entry)
    logger.info(
        "audit_event",
        extra={
            "actor_role": actor_role.value,
            "action": action,
            "entity_type": entity_type,
            "entity_id": str(entity_id),
            "outcome": outcome,
        },
    )
    return entry
