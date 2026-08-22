from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from operations_automation_platform.api.app import create_app
from operations_automation_platform.pipeline import run as run_legacy_pipeline


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app("sqlite+pysqlite:///:memory:"))


VIEWER = {"X-Role": "viewer"}
OPERATOR = {"X-Role": "operator"}
ADMIN = {"X-Role": "admin"}


def test_health_ready_and_seeded_devices(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/ready").json() == {"status": "ready"}
    assert client.get("/readiness").json() == {"status": "ready"}
    metrics = client.get("/metrics").json()
    devices = client.get("/devices", headers=VIEWER).json()

    assert len(devices) == 3
    assert devices[0]["external_id"] == "LAB-001"
    assert metrics["devices"] == 3


def test_create_device_and_read_it_back(client: TestClient) -> None:
    response = client.post(
        "/devices",
        headers=ADMIN,
        json={
            "external_id": "LAB-010",
            "name": "East bench gateway",
            "device_type": "gateway",
            "organization_id": 1,
        },
    )

    assert response.status_code == 201
    created = response.json()
    assert client.get(f"/devices/{created['id']}", headers=VIEWER).json()["external_id"] == "LAB-010"
    audit = client.get("/audit", headers=ADMIN).json()
    assert any(entry["action"] == "device_created" for entry in audit)


def test_rbac_requires_role_and_blocks_forbidden_operation(client: TestClient) -> None:
    assert client.get("/devices").status_code == 401
    response = client.post(
        "/devices",
        headers=VIEWER,
        json={
            "external_id": "LAB-RBAC",
            "name": "Forbidden bench gateway",
            "device_type": "gateway",
            "organization_id": 1,
        },
    )
    assert response.status_code == 403


def test_duplicate_device_returns_conflict(client: TestClient) -> None:
    response = client.post(
        "/devices",
        headers=ADMIN,
        json={
            "external_id": "LAB-001",
            "name": "Duplicate bench sensor",
            "device_type": "sensor",
            "organization_id": 1,
        },
    )

    assert response.status_code == 409


def test_missing_device_returns_not_found(client: TestClient) -> None:
    assert client.get("/devices/999", headers=VIEWER).status_code == 404


def test_event_creation_generates_alert(client: TestClient) -> None:
    response = client.post(
        "/events",
        headers=OPERATOR,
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
    assert client.get("/events", headers=VIEWER).json()[0]["event_id"] == "EVT-TEST-001"
    alerts = client.get("/alerts", headers=VIEWER).json()
    assert {alert["severity"] for alert in alerts} == {"warning"}
    assert len(alerts) == 2
    audit = client.get("/audit", headers=ADMIN).json()
    assert {"event_created", "alert_created"} <= {entry["action"] for entry in audit}


def test_event_for_unknown_device_returns_not_found(client: TestClient) -> None:
    response = client.post(
        "/events",
        headers=OPERATOR,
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


def test_concurrent_duplicate_device_creation_keeps_one_logical_entity(tmp_path: Path) -> None:
    db_path = tmp_path / "concurrency.sqlite3"
    app = create_app(f"sqlite+pysqlite:///{db_path}")
    payload = {
        "external_id": "LAB-CONCURRENT",
        "name": "Concurrent gateway",
        "device_type": "gateway",
        "organization_id": 1,
    }

    def create_duplicate() -> int:
        with TestClient(app) as local_client:
            return local_client.post("/devices", headers=ADMIN, json=payload).status_code

    with ThreadPoolExecutor(max_workers=2) as executor:
        statuses = sorted(executor.map(lambda _: create_duplicate(), range(2)))

    assert statuses == [201, 409]
    devices = [
        device
        for device in TestClient(app).get("/devices", headers=VIEWER).json()
        if device["external_id"] == "LAB-CONCURRENT"
    ]
    assert len(devices) == 1


def test_legacy_pipeline_still_exports_synthetic_events(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[1]
    events, matches = run_legacy_pipeline(
        root / "data" / "sample" / "devices.json",
        tmp_path / "events.jsonl",
    )

    assert events == 3
    assert matches == 4
    assert (tmp_path / "events.jsonl").read_text(encoding="utf-8").count("\n") == 3
