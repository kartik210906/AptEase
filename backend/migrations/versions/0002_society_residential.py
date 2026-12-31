"""Add society application workflow and residential structures.

Revision ID: 0002_society_residential
Revises: 0001_phase2_auth
"""

from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0002_society_residential"
down_revision: str | None = "0001_phase2_auth"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("societies") as batch:
        batch.add_column(sa.Column("status", sa.String(20), nullable=False, server_default="active"))
    with op.batch_alter_table("society_memberships") as batch:
        batch.drop_constraint("uq_membership_user_society", type_="unique")
        batch.create_unique_constraint("uq_membership_user_society_role", ["user_id", "society_id", "role_code"])

    op.create_table("society_registration_applications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("tracking_token_hash", sa.String(64), nullable=False),
        sa.Column("status", sa.String(40), nullable=False, server_default="submitted"),
        sa.Column("society_name", sa.String(160), nullable=False),
        sa.Column("slug", sa.String(100)),
        sa.Column("registration_number", sa.String(120)),
        sa.Column("contact_name", sa.String(100), nullable=False),
        sa.Column("contact_email", sa.String(254), nullable=False),
        sa.Column("contact_phone", sa.String(40), nullable=False),
        sa.Column("address", sa.String(300), nullable=False),
        sa.Column("city", sa.String(100), nullable=False),
        sa.Column("region", sa.String(100), nullable=False),
        sa.Column("country", sa.String(100), nullable=False),
        sa.Column("postal_code", sa.String(24), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("structure", sa.JSON()),
        sa.Column("submitted_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("society_id", sa.Integer(), sa.ForeignKey("societies.id", ondelete="SET NULL")),
        sa.Column("additional_info_request", sa.Text()),
        sa.Column("rejection_reason", sa.Text()),
        sa.Column("reviewed_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True)),
        sa.Column("reviewed_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("tracking_token_hash", name="uq_registration_tracking_token"),
        sa.UniqueConstraint("society_id", name="uq_registration_activated_society"),
    )
    op.create_index("ix_society_registration_applications_tracking_token_hash", "society_registration_applications", ["tracking_token_hash"], unique=True)
    op.create_index("ix_society_registration_applications_status", "society_registration_applications", ["status"])
    op.create_index("ix_society_registration_applications_contact_email", "society_registration_applications", ["contact_email"])

    op.create_table("society_registration_reviews",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("application_id", sa.Integer(), sa.ForeignKey("society_registration_applications.id", ondelete="CASCADE"), nullable=False),
        sa.Column("reviewer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("action", sa.String(40), nullable=False),
        sa.Column("note", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_society_registration_reviews_application_id", "society_registration_reviews", ["application_id"])

    op.create_table("buildings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("society_id", sa.Integer(), sa.ForeignKey("societies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("code", sa.String(40)),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("society_id", "name", name="uq_building_society_name"),
    )
    op.create_index("ix_buildings_society_id", "buildings", ["society_id"])
    op.create_table("wings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("building_id", sa.Integer(), sa.ForeignKey("buildings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("code", sa.String(40)),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("building_id", "name", name="uq_wing_building_name"),
    )
    op.create_index("ix_wings_building_id", "wings", ["building_id"])
    op.create_table("floors",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("wing_id", sa.Integer(), sa.ForeignKey("wings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("level_number", sa.Integer(), nullable=False),
        sa.Column("label", sa.String(80), nullable=False),
        sa.Column("flat_capacity", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("wing_id", "level_number", name="uq_floor_wing_level"),
        sa.CheckConstraint("flat_capacity >= 0", name="ck_floor_capacity_nonnegative"),
    )
    op.create_index("ix_floors_wing_id", "floors", ["wing_id"])
    op.create_table("flats",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("floor_id", sa.Integer(), sa.ForeignKey("floors.id", ondelete="CASCADE"), nullable=False),
        sa.Column("unit_number", sa.String(40), nullable=False),
        sa.Column("max_occupants", sa.Integer(), nullable=False, server_default="8"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("floor_id", "unit_number", name="uq_flat_floor_unit"),
        sa.CheckConstraint("max_occupants > 0", name="ck_flat_max_occupants_positive"),
    )
    op.create_index("ix_flats_floor_id", "flats", ["floor_id"])
    op.create_index("ix_flats_floor_active", "flats", ["floor_id", "is_active"])

    op.create_table("resident_profiles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("society_id", sa.Integer(), sa.ForeignKey("societies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("membership_id", sa.Integer(), sa.ForeignKey("society_memberships.id", ondelete="CASCADE"), nullable=False),
        sa.Column("phone", sa.String(40)),
        sa.Column("emergency_contact_name", sa.String(100)),
        sa.Column("emergency_contact_phone", sa.String(40)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "society_id", name="uq_resident_profile_user_society"),
        sa.UniqueConstraint("membership_id", name="uq_resident_profile_membership"),
    )
    op.create_index("ix_resident_profiles_user_id", "resident_profiles", ["user_id"])
    op.create_index("ix_resident_profiles_society_id", "resident_profiles", ["society_id"])
    op.create_table("flat_occupancies",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("flat_id", sa.Integer(), sa.ForeignKey("flats.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("membership_id", sa.Integer(), sa.ForeignKey("society_memberships.id", ondelete="CASCADE"), nullable=False),
        sa.Column("occupancy_role", sa.String(24), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="active"),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True)),
        sa.Column("authorized_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.CheckConstraint("occupancy_role IN ('owner','tenant','family_member')", name="ck_flat_occupancy_role"),
        sa.CheckConstraint("status IN ('active','ended')", name="ck_flat_occupancy_status"),
    )
    op.create_index("ix_flat_occupancies_flat_id", "flat_occupancies", ["flat_id"])
    op.create_index("ix_flat_occupancies_user_id", "flat_occupancies", ["user_id"])
    op.create_index("ix_flat_occupancies_membership_status", "flat_occupancies", ["membership_id", "status"])
    op.create_index("uq_flat_occupancy_active_user", "flat_occupancies", ["flat_id", "user_id"], unique=True, postgresql_where=sa.text("status = 'active'"), sqlite_where=sa.text("status = 'active'"))

    op.create_table("resident_invitations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("society_id", sa.Integer(), sa.ForeignKey("societies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("flat_id", sa.Integer(), sa.ForeignKey("flats.id", ondelete="CASCADE"), nullable=False),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("occupancy_role", sa.String(24), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="pending"),
        sa.Column("invited_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("accepted_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("occupancy_role IN ('owner','tenant','family_member')", name="ck_resident_invitation_role"),
        sa.UniqueConstraint("token_hash", name="uq_resident_invitation_token"),
    )
    op.create_index("ix_resident_invitations_society_id", "resident_invitations", ["society_id"])
    op.create_index("ix_resident_invitations_flat_id", "resident_invitations", ["flat_id"])
    op.create_index("ix_resident_invitations_email", "resident_invitations", ["email"])
    op.create_index("ix_resident_invitations_token_hash", "resident_invitations", ["token_hash"], unique=True)


def downgrade() -> None:
    for table in ("resident_invitations", "flat_occupancies", "resident_profiles", "flats", "floors", "wings", "buildings", "society_registration_reviews", "society_registration_applications"):
        op.drop_table(table)
    with op.batch_alter_table("society_memberships") as batch:
        batch.drop_constraint("uq_membership_user_society_role", type_="unique")
        batch.create_unique_constraint("uq_membership_user_society", ["user_id", "society_id"])
    with op.batch_alter_table("societies") as batch:
        batch.drop_column("status")
