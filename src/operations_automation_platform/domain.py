from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class Device:
    device_id: str
    organization: str
    device_type: str


@dataclass(frozen=True)
class DeviceEvent:
    event_id: str
    device_id: str
    timestamp: datetime
    status: str
    category: str
    battery_level: int
    signal_level: int

    def to_dict(self) -> dict:
        payload = asdict(self)
        payload["timestamp"] = self.timestamp.isoformat()
        return payload


@dataclass(frozen=True)
class RuleMatch:
    rule_id: str
    event_id: str
    device_id: str
    severity: str
    summary: str


def utc_now() -> datetime:
    return datetime.now(timezone.utc)
