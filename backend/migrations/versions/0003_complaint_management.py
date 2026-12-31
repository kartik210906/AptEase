"""Add persistent complaint management and resolution history.

Revision ID: 0003_complaint_management
Revises: 0002_society_residential
"""

from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0003_complaint_management"
down_revision: str | None = "0002_society_residential"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table("complaint_categories",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(80), nullable=False, unique=True),
        sa.Column("slug", sa.String(80), nullable=False, unique=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    categories = sa.table("complaint_categories", sa.column("name", sa.String), sa.column("slug", sa.String))
    op.bulk_insert(categories, [
        {"name": "Plumbing", "slug": "plumbing"}, {"name": "Electrical", "slug": "electrical"},
        {"name": "Lift", "slug": "lift"}, {"name": "Housekeeping", "slug": "housekeeping"},
        {"name": "Security", "slug": "security"}, {"name": "Common area", "slug": "common-area"},
        {"name": "Other", "slug": "other"},
    ])
    op.create_table("complaints",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("complaint_number", sa.String(24), nullable=False),
        sa.Column("society_id", sa.Integer(), sa.ForeignKey("societies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("flat_id", sa.Integer(), sa.ForeignKey("flats.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("resident_profile_id", sa.Integer(), sa.ForeignKey("resident_profiles.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("category_id", sa.Integer(), sa.ForeignKey("complaint_categories.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("title", sa.String(120), nullable=False), sa.Column("description", sa.Text(), nullable=False),
        sa.Column("priority", sa.String(16), nullable=False, server_default="normal"),
        sa.Column("status", sa.String(20), nullable=False, server_default="submitted"),
        sa.Column("assigned_staff_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("assigned_staff_name", sa.String(100)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("complaint_number", name="uq_complaint_number"),
        sa.CheckConstraint("priority IN ('low','normal','high','urgent')", name="ck_complaint_priority"),
        sa.CheckConstraint("status IN ('submitted','under_review','assigned','in_progress','resolved','closed','reopened')", name="ck_complaint_status"),
    )
    op.create_index("ix_complaints_society_status_created", "complaints", ["society_id", "status", "created_at"])
    op.create_index("ix_complaints_resident_created", "complaints", ["resident_profile_id", "created_at"])

    op.create_table("complaint_updates",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("complaint_id", sa.Integer(), sa.ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False),
        sa.Column("author_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False), sa.Column("body", sa.Text(), nullable=False),
        sa.Column("from_status", sa.String(20)), sa.Column("to_status", sa.String(20)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("kind IN ('status','comment','progress','resolution','reopen','feedback')", name="ck_complaint_update_kind"),
    )
    op.create_index("ix_complaint_updates_complaint_id", "complaint_updates", ["complaint_id"])
    op.create_table("complaint_attachments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("complaint_id", sa.Integer(), sa.ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False),
        sa.Column("uploaded_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("filename", sa.String(180), nullable=False), sa.Column("content_type", sa.String(80), nullable=False),
        sa.Column("byte_size", sa.Integer(), nullable=False), sa.Column("content", sa.LargeBinary(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_complaint_attachments_complaint_id", "complaint_attachments", ["complaint_id"])
    op.create_table("complaint_assignments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("complaint_id", sa.Integer(), sa.ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False),
        sa.Column("assigned_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("assigned_staff_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("assigned_staff_name", sa.String(100), nullable=False), sa.Column("note", sa.Text()),
        sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=False), sa.Column("ended_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_complaint_assignments_complaint_id", "complaint_assignments", ["complaint_id"])
    op.create_table("complaint_resolutions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("complaint_id", sa.Integer(), sa.ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False),
        sa.Column("resolved_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False), sa.Column("status", sa.String(16), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("accepted_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_complaint_resolutions_complaint_id", "complaint_resolutions", ["complaint_id"])
    op.create_table("complaint_feedback",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("resolution_id", sa.Integer(), sa.ForeignKey("complaint_resolutions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("resident_profile_id", sa.Integer(), sa.ForeignKey("resident_profiles.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=False), sa.Column("comment", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("resolution_id", name="uq_complaint_feedback_resolution"),
        sa.CheckConstraint("rating >= 1 AND rating <= 5", name="ck_complaint_feedback_rating"),
    )


def downgrade() -> None:
    for table in ("complaint_feedback", "complaint_resolutions", "complaint_assignments", "complaint_attachments", "complaint_updates", "complaints", "complaint_categories"):
        op.drop_table(table)
