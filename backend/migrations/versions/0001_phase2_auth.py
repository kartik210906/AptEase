"""Add role scoped auth, refresh sessions, reset tokens, and society memberships.

Revision ID: 0001_phase2_auth
Revises:
"""

from datetime import datetime, timezone
from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0001_phase2_auth"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    old_users = "users" in inspector.get_table_names()
    legacy = []
    if old_users:
        legacy = bind.execute(sa.text("SELECT id, name, email, role, password_hash, created_at FROM users")).mappings().all()
        if "sessions" in inspector.get_table_names():
            op.drop_table("sessions")  # Old opaque sessions are intentionally revoked at migration.
        op.drop_table("users")

    op.create_table("roles",
        sa.Column("code", sa.String(32), primary_key=True),
        sa.Column("label", sa.String(80), nullable=False),
    )
    op.create_table("users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("disabled_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_table("user_roles",
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("role_code", sa.String(32), sa.ForeignKey("roles.code"), primary_key=True),
    )
    op.create_table("societies",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("slug", sa.String(100), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("slug", name="uq_societies_slug"),
    )
    op.create_index("ix_societies_slug", "societies", ["slug"], unique=True)
    op.create_table("society_memberships",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("society_id", sa.Integer(), sa.ForeignKey("societies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role_code", sa.String(32), sa.ForeignKey("roles.code"), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "society_id", name="uq_membership_user_society"),
    )
    op.create_index("ix_society_memberships_user_id", "society_memberships", ["user_id"])
    op.create_index("ix_society_memberships_society_id", "society_memberships", ["society_id"])
    op.create_table("auth_sessions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role_code", sa.String(32), sa.ForeignKey("roles.code"), nullable=False),
        sa.Column("society_id", sa.Integer(), sa.ForeignKey("societies.id", ondelete="CASCADE")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_auth_sessions_user_id", "auth_sessions", ["user_id"])
    op.create_table("refresh_tokens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("session_id", sa.String(36), sa.ForeignKey("auth_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.Column("replaced_by_hash", sa.String(64)),
        sa.UniqueConstraint("token_hash", name="uq_refresh_tokens_hash"),
    )
    op.create_index("ix_refresh_tokens_session_id", "refresh_tokens", ["session_id"])
    op.create_index("ix_refresh_tokens_token_hash", "refresh_tokens", ["token_hash"], unique=True)
    op.create_table("password_reset_tokens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("token_hash", name="uq_password_reset_tokens_hash"),
    )
    op.create_index("ix_password_reset_tokens_user_id", "password_reset_tokens", ["user_id"])
    op.create_index("ix_password_reset_tokens_token_hash", "password_reset_tokens", ["token_hash"], unique=True)
    if "resident_state" not in inspector.get_table_names():
        op.create_table("resident_state",
            sa.Column("resident_id", sa.String(100), primary_key=True),
            sa.Column("state_key", sa.String(64), primary_key=True),
            sa.Column("value_json", sa.Text(), nullable=False),
            sa.Column("updated_at", sa.String(40), nullable=False),
        )

    now = datetime.now(timezone.utc)
    bind.execute(sa.text("INSERT INTO roles (code, label) VALUES ('resident', 'Resident'), ('society_admin', 'Society Admin'), ('super_admin', 'Super Admin')"))
    for row in legacy:
        role = "society_admin" if row["role"] == "admin" else "resident"
        bind.execute(sa.text("INSERT INTO users (id, name, email, password_hash, created_at) VALUES (:id,:name,:email,:password_hash,:created_at)"), {
            "id": row["id"], "name": row["name"], "email": row["email"], "password_hash": row["password_hash"], "created_at": row["created_at"],
        })
        bind.execute(sa.text("INSERT INTO user_roles (user_id, role_code) VALUES (:id,:role)"), {"id": row["id"], "role": role})
        if role == "society_admin":
            slug = f"legacy-account-{row['id']}"
            result = bind.execute(sa.text("INSERT INTO societies (name, slug, created_at) VALUES (:name,:slug,:created)"), {
                "name": f"Legacy society account {row['id']} — setup required", "slug": slug, "created": now,
            })
            society_id = result.lastrowid
            bind.execute(sa.text("INSERT INTO society_memberships (user_id, society_id, role_code, status, created_at) VALUES (:user_id,:society_id,'society_admin','pending',:created)"), {
                "user_id": row["id"], "society_id": society_id, "created": now,
            })


def downgrade() -> None:
    for table in ("resident_state", "password_reset_tokens", "refresh_tokens", "auth_sessions", "society_memberships", "societies", "user_roles", "users", "roles"):
        op.drop_table(table)
