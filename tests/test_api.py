from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from operations_automation_platform.api.app import create_app
from operations_automation_platform.pipeline import run as run_legacy_pipeline


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app("sqlite+pysqlite:///:memory:"))


def test_health_ready_and_seeded_devices(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/ready").json() == {"status": "ready"}
    devices = client.get("/devices").json()

    assert len(devices) == 3
    assert devices[0]["external_id"] == "LAB-001"


def test_create_device_and_read_it_back(client: TestClient) -> None:
    response = client.post(
        "/devices",
        json={
            "external_id": "LAB-010",
            "name": "East bench gateway",
            "device_type": "gateway",
            "organization_id": 1,
        },
    )

    assert response.status_code == 201
    created = response.json()
    assert client.get(f"/devices/{created['id']}").json()["external_id"] == "LAB-010"


def test_duplicate_device_returns_conflict(client: TestClient) -> None:
    response = client.post(
        "/devices",
        json={
            "external_id": "LAB-001",
            "name": "Duplicate bench sensor",
            "device_type": "sensor",
            "organization_id": 1,
        },
    )

    assert response.status_code == 409


def test_missing_device_returns_not_found(client: TestClient) -> None:
    assert client.get("/devices/999").status_code == 404


def test_event_creation_generates_alert(client: TestClient) -> None:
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
    assert client.get("/events").json()[0]["event_id"] == "EVT-TEST-001"
    alerts = client.get("/alerts").json()
    assert {alert["severity"] for alert in alerts} == {"warning"}
    assert len(alerts) == 2


def test_event_for_unknown_device_returns_not_found(client: TestClient) -> None:
    response = client.post(
        "/events",
        json={
            "event_id": "EVT-MISSING-DEVICE",
            "device_id": 999,
            "category": "heartbeat",
            "status": "online",
            "battery_level": 95,
            "signal_level": 90,
        },
    )

    assert response.status_code == 404


def test_legacy_pipeline_still_exports_synthetic_events(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[1]
    events, matches = run_legacy_pipeline(
        root / "data" / "sample" / "devices.json",
        tmp_path / "events.jsonl",
    )

    assert events == 3
    assert matches == 4
    assert (tmp_path / "events.jsonl").read_text(encoding="utf-8").count("\n") == 3
