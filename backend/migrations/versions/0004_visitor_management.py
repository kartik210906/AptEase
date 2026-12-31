"""Add resident visitor passes, walk-in requests and verified visit events.

Revision ID: 0004_visitor_management
Revises: 0003_complaint_management
"""

from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0004_visitor_management"
down_revision: str | None = "0003_complaint_management"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table("visitor_passes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("pass_code", sa.String(24), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("society_id", sa.Integer(), sa.ForeignKey("societies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("flat_id", sa.Integer(), sa.ForeignKey("flats.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("resident_profile_id", sa.Integer(), sa.ForeignKey("resident_profiles.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("visitor_name", sa.String(100), nullable=False), sa.Column("visitor_phone", sa.String(40)),
        sa.Column("relationship_label", sa.String(60), nullable=False), sa.Column("purpose", sa.String(160), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False), sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="approved"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("pass_code", name="uq_visitor_pass_code"),
        sa.UniqueConstraint("token_hash", name="uq_visitor_pass_token_hash"),
        sa.CheckConstraint("status IN ('approved','revoked','used')", name="ck_visitor_pass_status"),
    )
    op.create_index("ix_visitor_passes_society_status_expires", "visitor_passes", ["society_id", "status", "expires_at"])
    op.create_table("visitor_requests",
        sa.Column("id", sa.Integer(), primary_key=True), sa.Column("request_code", sa.String(24), nullable=False, unique=True),
        sa.Column("society_id", sa.Integer(), sa.ForeignKey("societies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("flat_id", sa.Integer(), sa.ForeignKey("flats.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("resident_profile_id", sa.Integer(), sa.ForeignKey("resident_profiles.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("requested_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("visitor_name", sa.String(100), nullable=False), sa.Column("visitor_phone", sa.String(40)),
        sa.Column("relationship_label", sa.String(60), nullable=False), sa.Column("purpose", sa.String(160), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="pending"),
        sa.Column("decision_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("decision_note", sa.Text()), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True)), sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status IN ('pending','approved','denied','expired','revoked')", name="ck_visitor_request_status"),
    )
    op.create_index("ix_visitor_requests_society_status_created", "visitor_requests", ["society_id", "status", "created_at"])
    op.create_index("ix_visitor_requests_resident_status", "visitor_requests", ["resident_profile_id", "status"])
    op.create_table("visitor_authorizations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("authorization_code", sa.String(24), nullable=False, unique=True),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("society_id", sa.Integer(), sa.ForeignKey("societies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("flat_id", sa.Integer(), sa.ForeignKey("flats.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("resident_profile_id", sa.Integer(), sa.ForeignKey("resident_profiles.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("visitor_name", sa.String(100), nullable=False), sa.Column("visitor_phone", sa.String(40)),
        sa.Column("relationship_label", sa.String(60), nullable=False), sa.Column("purpose", sa.String(160), nullable=False),
        sa.Column("valid_from", sa.DateTime(timezone=True), nullable=False), sa.Column("valid_until", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("status IN ('active','revoked')", name="ck_visitor_authorization_status"),
    )
    op.create_index("ix_visitor_authorizations_society_status_until", "visitor_authorizations", ["society_id", "status", "valid_until"])
    op.create_table("visitor_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("society_id", sa.Integer(), sa.ForeignKey("societies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("flat_id", sa.Integer(), sa.ForeignKey("flats.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("visitor_pass_id", sa.Integer(), sa.ForeignKey("visitor_passes.id", ondelete="CASCADE")),
        sa.Column("visitor_request_id", sa.Integer(), sa.ForeignKey("visitor_requests.id", ondelete="CASCADE")),
        sa.Column("authorization_id", sa.Integer(), sa.ForeignKey("visitor_authorizations.id", ondelete="CASCADE")),
        sa.Column("visit_cycle", sa.String(36)), sa.Column("event_type", sa.String(8), nullable=False),
        sa.Column("visitor_name", sa.String(100), nullable=False),
        sa.Column("verified_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("event_type IN ('entry','exit')", name="ck_visitor_event_type"),
        sa.CheckConstraint("(visitor_pass_id IS NOT NULL AND visitor_request_id IS NULL AND authorization_id IS NULL) OR (visitor_pass_id IS NULL AND visitor_request_id IS NOT NULL AND authorization_id IS NULL) OR (visitor_pass_id IS NULL AND visitor_request_id IS NULL AND authorization_id IS NOT NULL)", name="ck_visitor_event_source"),
        sa.CheckConstraint("(authorization_id IS NULL AND visit_cycle IS NULL) OR (authorization_id IS NOT NULL AND visit_cycle IS NOT NULL)", name="ck_visitor_event_cycle"),
    )
    op.create_index("ix_visitor_events_society_occurred", "visitor_events", ["society_id", "occurred_at"])
    op.create_index("ix_visitor_events_flat_occurred", "visitor_events", ["flat_id", "occurred_at"])
    op.create_index("uq_visitor_pass_event_once", "visitor_events", ["visitor_pass_id", "event_type"], unique=True, postgresql_where=sa.text("visitor_pass_id IS NOT NULL"), sqlite_where=sa.text("visitor_pass_id IS NOT NULL"))
    op.create_index("uq_visitor_request_event_once", "visitor_events", ["visitor_request_id", "event_type"], unique=True, postgresql_where=sa.text("visitor_request_id IS NOT NULL"), sqlite_where=sa.text("visitor_request_id IS NOT NULL"))
    op.create_index("uq_visitor_authorization_cycle_event", "visitor_events", ["authorization_id", "visit_cycle", "event_type"], unique=True, postgresql_where=sa.text("authorization_id IS NOT NULL"), sqlite_where=sa.text("authorization_id IS NOT NULL"))


def downgrade() -> None:
    op.drop_table("visitor_events")
    op.drop_table("visitor_authorizations")
    op.drop_table("visitor_requests")
    op.drop_table("visitor_passes")
