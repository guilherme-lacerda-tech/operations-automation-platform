from __future__ import annotations

from fastapi.testclient import TestClient

from operations_automation_platform.api.app import create_app


def test_health_and_seeded_devices() -> None:
    client = TestClient(create_app("sqlite+pysqlite:///:memory:"))

    assert client.get("/health").json() == {"status": "ok"}
    devices = client.get("/devices").json()

    assert len(devices) == 3
    assert devices[0]["external_id"] == "LAB-001"


def test_event_creation_generates_alert() -> None:
    client = TestClient(create_app("sqlite+pysqlite:///:memory:"))

    response = client.post(
        "/events",
        json={
            "event_id": "EVT-TEST-001",
            "device_id": 2,
            "category": "sensor_warning",
            "status": "degraded",
            "battery_level": 20,
            "signal_level": 31,
        },
    )

    assert response.status_code == 201
    alerts = client.get("/alerts").json()
    assert {alert["severity"] for alert in alerts} == {"warning"}
    assert len(alerts) == 2
