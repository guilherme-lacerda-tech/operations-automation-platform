from __future__ import annotations

import json
from pathlib import Path

from .domain import Device, DeviceEvent, utc_now


class SyntheticOperationsApi:
    def __init__(self, devices: list[Device]) -> None:
        self.devices = devices

    @classmethod
    def from_file(cls, path: Path) -> "SyntheticOperationsApi":
        return cls([Device(**item) for item in json.loads(path.read_text(encoding="utf-8"))])

    def fetch_events(self) -> list[DeviceEvent]:
        now = utc_now()
        return [
            DeviceEvent("EVT-001", self.devices[0].device_id, now, "online", "heartbeat", 86, 78),
            DeviceEvent("EVT-002", self.devices[1].device_id, now, "degraded", "sensor_warning", 24, 33),
            DeviceEvent("EVT-003", self.devices[2].device_id, now, "offline", "communication_error", 57, 0),
        ]
