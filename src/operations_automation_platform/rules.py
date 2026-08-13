from __future__ import annotations

from .domain import DeviceEvent, RuleMatch


def evaluate(event: DeviceEvent) -> list[RuleMatch]:
    matches: list[RuleMatch] = []
    if event.status == "offline":
        matches.append(RuleMatch("device_offline", event.event_id, event.device_id, "critical", "Device is offline."))
    if event.battery_level < 30:
        matches.append(RuleMatch("low_battery", event.event_id, event.device_id, "warning", "Battery is below threshold."))
    if event.signal_level < 35:
        matches.append(RuleMatch("weak_signal", event.event_id, event.device_id, "warning", "Signal is below threshold."))
    return matches
