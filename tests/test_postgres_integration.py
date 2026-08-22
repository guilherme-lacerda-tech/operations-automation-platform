from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import sys
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError

from operations_automation_platform.api.app import create_app
from operations_automation_platform.core.logging import JsonFormatter


REPO_ROOT = Path(__file__).resolve().parents[1]
POSTGRES_ENV = "POSTGRES_TEST_DATABASE_URL"
ADMIN = {"X-Role": "admin"}
OPERATOR = {"X-Role": "operator"}
VIEWER = {"X-Role": "viewer"}


@pytest.fixture(scope="session")
def postgres_admin_url() -> str:
    database_url = os.getenv(POSTGRES_ENV)
    if not database_url:
        pytest.skip(f"{POSTGRES_ENV} not set; PostgreSQL integration tests are opt-in.")
    if make_url(database_url).get_backend_name() != "postgresql":
        pytest.fail(f"{POSTGRES_ENV} must use PostgreSQL, not SQLite or another dialect.")
    return database_url


@pytest.fixture()
def postgres_database_url(postgres_admin_url: str) -> Iterator[str]:
    db_name = f"operations_pg_{uuid4().hex[:12]}"
    create_database(postgres_admin_url, db_name)
    database_url = make_url(postgres_admin_url).set(database=db_name).render_as_string(hide_password=False)
    try:
        yield database_url
    finally:
        drop_database(postgres_admin_url, db_name)


def create_database(admin_url: str, db_name: str) -> None:
    assert re.fullmatch(r"[a-z0-9_]+", db_name)
    engine = create_engine(admin_url, future=True, isolation_level="AUTOCOMMIT")
    try:
        with engine.connect() as connection:
            connection.execute(text(f'DROP DATABASE IF EXISTS "{db_name}" WITH (FORCE)'))
            connection.execute(text(f'CREATE DATABASE "{db_name}"'))
    finally:
        engine.dispose()


def drop_database(admin_url: str, db_name: str) -> None:
    assert re.fullmatch(r"[a-z0-9_]+", db_name)
    engine = create_engine(admin_url, future=True, isolation_level="AUTOCOMMIT")
    try:
        with engine.connect() as connection:
            connection.execute(text(f'DROP DATABASE IF EXISTS "{db_name}" WITH (FORCE)'))
    finally:
        engine.dispose()


def run_alembic(database_url: str, *args: str) -> None:
    assert make_url(database_url).get_backend_name() == "postgresql"
    env = os.environ.copy()
    env["DATABASE_URL"] = database_url
    env["PYTHONPATH"] = str(REPO_ROOT / "src")
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "-c", "alembic.ini", *args],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_postgres_connection_and_fresh_migration_validates_schema(postgres_database_url: str) -> None:
    run_alembic(postgres_database_url, "upgrade", "head")
    engine = create_engine(postgres_database_url, future=True)
    try:
        assert engine.dialect.name == "postgresql"
        inspector = inspect(engine)
        assert {
            "organizations",
            "devices",
            "events",
            "automation_rules",
            "alerts",
            "audit_logs",
            "alembic_version",
        } <= set(inspector.get_table_names())

        with engine.connect() as connection:
            assert connection.scalar(text("select version()")).startswith("PostgreSQL")
            assert connection.scalar(text("select version_num from alembic_version")) == "0002_audit_indexes"

        device_foreign_keys = inspector.get_foreign_keys("devices")
        event_foreign_keys = inspector.get_foreign_keys("events")
        alert_foreign_keys = inspector.get_foreign_keys("alerts")
        assert any(fk["referred_table"] == "organizations" for fk in device_foreign_keys)
        assert any(fk["referred_table"] == "devices" for fk in event_foreign_keys)
        assert {"organizations", "devices", "events", "automation_rules"} <= {
            fk["referred_table"] for fk in alert_foreign_keys
        }

        device_unique_constraints = inspector.get_unique_constraints("devices")
        event_unique_constraints = inspector.get_unique_constraints("events")
        rule_unique_constraints = inspector.get_unique_constraints("automation_rules")
        alert_unique_constraints = inspector.get_unique_constraints("alerts")
        assert any(constraint["column_names"] == ["external_id"] for constraint in device_unique_constraints)
        assert any(constraint["column_names"] == ["event_id"] for constraint in event_unique_constraints)
        assert any(constraint["name"] == "uq_automation_rules_org_name" for constraint in rule_unique_constraints)
        assert any(constraint["name"] == "uq_alerts_event_rule" for constraint in alert_unique_constraints)

        checks_by_table = {
            table: {constraint["name"] for constraint in inspector.get_check_constraints(table)}
            for table in ("devices", "events", "automation_rules", "alerts")
        }
        assert "ck_devices_status_known" in checks_by_table["devices"]
        assert {"ck_events_battery_level_range", "ck_events_signal_level_range"} <= checks_by_table["events"]
        assert {
            "ck_automation_rules_severity_known",
            "ck_automation_rules_min_battery_range",
            "ck_automation_rules_min_signal_range",
        } <= checks_by_table["automation_rules"]
        assert {"ck_alerts_severity_known", "ck_alerts_status_known"} <= checks_by_table["alerts"]

        indexes_by_table = {table: {index["name"] for index in inspector.get_indexes(table)} for table in inspector.get_table_names()}
        assert "ix_devices_organization_status" in indexes_by_table["devices"]
        assert "ix_events_device_occurred_at" in indexes_by_table["events"]
        assert "ix_alerts_org_status_created" in indexes_by_table["alerts"]
        assert {"ix_audit_logs_created_at", "ix_audit_logs_actor_action"} <= indexes_by_table["audit_logs"]
    finally:
        engine.dispose()


def test_postgres_upgrade_from_previous_schema_preserves_synthetic_data(postgres_database_url: str) -> None:
    run_alembic(postgres_database_url, "upgrade", "0001_initial_schema")
    engine = create_engine(postgres_database_url, future=True)
    try:
        with engine.begin() as connection:
            organization_id = connection.scalar(
                text("insert into organizations (name) values ('Upgrade Lab') returning id")
            )
            device_id = connection.scalar(
                text(
                    """
                    insert into devices (external_id, name, device_type, status, organization_id)
                    values ('UPGRADE-DEVICE', 'Upgrade Device', 'gateway', 'active', :organization_id)
                    returning id
                    """
                ),
                {"organization_id": organization_id},
            )
            rule_id = connection.scalar(
                text(
                    """
                    insert into automation_rules
                        (organization_id, name, category, status, min_battery_level, min_signal_level, severity, enabled)
                    values
                        (:organization_id, 'Upgrade Low Battery', null, null, 25, null, 'warning', true)
                    returning id
                    """
                ),
                {"organization_id": organization_id},
            )
            connection.execute(
                text(
                    """
                    insert into events
                        (event_id, device_id, category, status, battery_level, signal_level, occurred_at)
                    values
                        ('UPGRADE-EVENT', :device_id, 'heartbeat', 'online', 74, 83, now())
                    """
                ),
                {"device_id": device_id},
            )
            assert rule_id is not None

        run_alembic(postgres_database_url, "upgrade", "head")

        inspector = inspect(engine)
        assert "audit_logs" in inspector.get_table_names()
        with engine.connect() as connection:
            assert connection.scalar(text("select count(*) from organizations where name = 'Upgrade Lab'")) == 1
            assert connection.scalar(text("select count(*) from devices where external_id = 'UPGRADE-DEVICE'")) == 1
            assert connection.scalar(text("select count(*) from events where event_id = 'UPGRADE-EVENT'")) == 1
            assert connection.scalar(text("select count(*) from automation_rules where id = :rule_id"), {"rule_id": rule_id}) == 1
            assert connection.scalar(text("select version_num from alembic_version")) == "0002_audit_indexes"
    finally:
        engine.dispose()


def test_postgres_api_rbac_audit_metrics_and_structured_logs(postgres_database_url: str) -> None:
    run_alembic(postgres_database_url, "upgrade", "head")
    app = create_app(postgres_database_url)
    client = TestClient(app)

    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/ready").json() == {"status": "ready"}
    assert client.get("/readiness").json() == {"status": "ready"}
    assert client.get("/devices").status_code == 401
    assert client.get("/devices", headers=VIEWER).status_code == 200
    assert client.post(
        "/devices",
        headers=VIEWER,
        json={
            "external_id": "RBAC-FORBIDDEN",
            "name": "RBAC forbidden",
            "device_type": "gateway",
            "organization_id": 1,
        },
    ).status_code == 403
    assert client.get("/audit", headers=VIEWER).status_code == 403

    create_response = client.post(
        "/devices",
        headers=ADMIN,
        json={
            "external_id": "PG-API-DEVICE",
            "name": "PostgreSQL API Device",
            "device_type": "gateway",
            "organization_id": 1,
        },
    )
    assert create_response.status_code == 201
    duplicate_response = client.post(
        "/devices",
        headers=ADMIN,
        json={
            "external_id": "PG-API-DEVICE",
            "name": "Duplicate PostgreSQL API Device",
            "device_type": "gateway",
            "organization_id": 1,
        },
    )
    assert duplicate_response.status_code == 409

    event_response = client.post(
        "/events",
        headers=OPERATOR,
        json={
            "event_id": "PG-API-EVENT",
            "device_id": 2,
            "category": "sensor_warning",
            "status": "degraded",
            "battery_level": 20,
            "signal_level": 31,
        },
    )
    assert event_response.status_code == 201

    metrics = client.get("/metrics").json()
    assert metrics["devices"] == 4
    assert metrics["events"] == 2
    assert metrics["alerts"] == 2
    assert metrics["open_alerts"] == 2
    assert metrics["audit_logs"] >= 3

    audit_actions = {entry["action"] for entry in client.get("/audit", headers=ADMIN).json()}
    assert {"device_created", "event_created", "alert_created"} <= audit_actions

    record = logging.LogRecord(
        name="operations_automation_platform.audit",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="audit_event",
        args=(),
        exc_info=None,
    )
    record.actor_role = "admin"
    record.action = "device_created"
    record.entity_type = "device"
    record.entity_id = "PG-API-DEVICE"
    record.outcome = "success"
    payload = json.loads(JsonFormatter().format(record))
    assert payload["message"] == "audit_event"
    assert payload["actor_role"] == "admin"
    assert payload["action"] == "device_created"
    assert payload["outcome"] == "success"


def test_postgres_constraints_and_transaction_rollback(postgres_database_url: str) -> None:
    run_alembic(postgres_database_url, "upgrade", "head")
    app = create_app(postgres_database_url)
    TestClient(app).get("/health")
    engine = create_engine(postgres_database_url, future=True)
    try:
        with pytest.raises(IntegrityError):
            with engine.begin() as connection:
                connection.execute(
                    text(
                        """
                        insert into devices (external_id, name, device_type, status, organization_id)
                        values ('BAD-FK', 'Bad FK Device', 'gateway', 'active', 999999)
                        """
                    )
                )

        with pytest.raises(IntegrityError):
            with engine.begin() as connection:
                connection.execute(
                    text(
                        """
                        insert into events
                            (event_id, device_id, category, status, battery_level, signal_level, occurred_at)
                        values
                            ('BAD-BATTERY', 1, 'heartbeat', 'online', 101, 80, now())
                        """
                    )
                )

        with pytest.raises(IntegrityError):
            with engine.begin() as connection:
                connection.execute(
                    text(
                        """
                        insert into devices (external_id, name, device_type, status, organization_id)
                        values ('TX-ROLLBACK', 'Rollback Device', 'gateway', 'active', 1)
                        """
                    )
                )
                connection.execute(
                    text(
                        """
                        insert into devices (external_id, name, device_type, status, organization_id)
                        values ('TX-BAD-STATUS', 'Bad Status Device', 'gateway', 'unknown', 1)
                        """
                    )
                )

        with engine.connect() as connection:
            assert connection.scalar(text("select count(*) from devices where external_id = 'TX-ROLLBACK'")) == 0
    finally:
        engine.dispose()


def test_postgres_concurrent_duplicate_creation_keeps_one_logical_device(postgres_database_url: str) -> None:
    run_alembic(postgres_database_url, "upgrade", "head")
    apps = [create_app(postgres_database_url) for _ in range(2)]
    payload = {
        "external_id": "PG-CONCURRENT",
        "name": "Concurrent PostgreSQL gateway",
        "device_type": "gateway",
        "organization_id": 1,
    }

    def create_duplicate(app_index: int) -> int:
        app = apps[app_index]
        with TestClient(app) as local_client:
            return local_client.post("/devices", headers=ADMIN, json=payload).status_code

    with ThreadPoolExecutor(max_workers=2) as executor:
        statuses = sorted(executor.map(create_duplicate, range(2)))

    assert statuses == [201, 409]

    engine = create_engine(postgres_database_url, future=True)
    try:
        with engine.connect() as connection:
            assert connection.scalar(text("select count(*) from devices where external_id = 'PG-CONCURRENT'")) == 1
    finally:
        engine.dispose()
