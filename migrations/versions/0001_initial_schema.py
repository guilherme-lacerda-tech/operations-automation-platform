"""create synthetic operations schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-08-13
"""

from alembic import op
import sqlalchemy as sa


revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "organizations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=120), nullable=False, unique=True),
    )
    op.create_table(
        "devices",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("external_id", sa.String(length=40), nullable=False, unique=True),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("device_type", sa.String(length=60), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id"), nullable=False),
        sa.CheckConstraint("status in ('active', 'inactive', 'maintenance')", name="ck_devices_status_known"),
    )
    op.create_index("ix_devices_external_id", "devices", ["external_id"], unique=True)
    op.create_index("ix_devices_organization_status", "devices", ["organization_id", "status"])
    op.create_table(
        "automation_rules",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("category", sa.String(length=60), nullable=True),
        sa.Column("status", sa.String(length=40), nullable=True),
        sa.Column("min_battery_level", sa.Integer(), nullable=True),
        sa.Column("min_signal_level", sa.Integer(), nullable=True),
        sa.Column("severity", sa.String(length=20), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.CheckConstraint(
            "severity in ('info', 'warning', 'critical')",
            name="ck_automation_rules_severity_known",
        ),
        sa.CheckConstraint(
            "min_battery_level is null or min_battery_level between 0 and 100",
            name="ck_automation_rules_min_battery_range",
        ),
        sa.CheckConstraint(
            "min_signal_level is null or min_signal_level between 0 and 100",
            name="ck_automation_rules_min_signal_range",
        ),
        sa.UniqueConstraint("organization_id", "name", name="uq_automation_rules_org_name"),
    )
    op.create_index("ix_automation_rules_org_enabled", "automation_rules", ["organization_id", "enabled"])
    op.create_table(
        "events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("event_id", sa.String(length=60), nullable=False, unique=True),
        sa.Column("device_id", sa.Integer(), sa.ForeignKey("devices.id"), nullable=False),
        sa.Column("category", sa.String(length=60), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("battery_level", sa.Integer(), nullable=False),
        sa.Column("signal_level", sa.Integer(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("battery_level between 0 and 100", name="ck_events_battery_level_range"),
        sa.CheckConstraint("signal_level between 0 and 100", name="ck_events_signal_level_range"),
    )
    op.create_index("ix_events_event_id", "events", ["event_id"], unique=True)
    op.create_index("ix_events_device_occurred_at", "events", ["device_id", "occurred_at"])
    op.create_table(
        "alerts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("organization_id", sa.Integer(), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("device_id", sa.Integer(), sa.ForeignKey("devices.id"), nullable=False),
        sa.Column("event_id", sa.Integer(), sa.ForeignKey("events.id"), nullable=False),
        sa.Column("rule_id", sa.Integer(), sa.ForeignKey("automation_rules.id"), nullable=False),
        sa.Column("severity", sa.String(length=20), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("severity in ('info', 'warning', 'critical')", name="ck_alerts_severity_known"),
        sa.CheckConstraint("status in ('open', 'closed')", name="ck_alerts_status_known"),
        sa.UniqueConstraint("event_id", "rule_id", name="uq_alerts_event_rule"),
    )
    op.create_index("ix_alerts_org_status_created", "alerts", ["organization_id", "status", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_alerts_org_status_created", table_name="alerts")
    op.drop_table("alerts")
    op.drop_index("ix_events_device_occurred_at", table_name="events")
    op.drop_index("ix_events_event_id", table_name="events")
    op.drop_table("events")
    op.drop_index("ix_automation_rules_org_enabled", table_name="automation_rules")
    op.drop_table("automation_rules")
    op.drop_index("ix_devices_organization_status", table_name="devices")
    op.drop_index("ix_devices_external_id", table_name="devices")
    op.drop_table("devices")
    op.drop_table("organizations")
