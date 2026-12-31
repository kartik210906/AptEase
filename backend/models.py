"""SQLAlchemy models for identities, sessions, society membership and portal state."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, JSON, LargeBinary, String, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Role(Base):
    __tablename__ = "roles"
    code: Mapped[str] = mapped_column(String(32), primary_key=True)
    label: Mapped[str] = mapped_column(String(80), nullable=False)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    disabled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    roles: Mapped[list[UserRole]] = relationship(back_populates="user", cascade="all, delete-orphan")
    memberships: Mapped[list[SocietyMembership]] = relationship(back_populates="user", cascade="all, delete-orphan")


class UserRole(Base):
    __tablename__ = "user_roles"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    role_code: Mapped[str] = mapped_column(ForeignKey("roles.code"), primary_key=True)
    user: Mapped[User] = relationship(back_populates="roles")


class Society(Base):
    __tablename__ = "societies"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    memberships: Mapped[list[SocietyMembership]] = relationship(back_populates="society", cascade="all, delete-orphan")
    buildings: Mapped[list[Building]] = relationship(back_populates="society", cascade="all, delete-orphan")
    resident_profiles: Mapped[list[ResidentProfile]] = relationship(back_populates="society", cascade="all, delete-orphan")


class SocietyMembership(Base):
    __tablename__ = "society_memberships"
    __table_args__ = (UniqueConstraint("user_id", "society_id", "role_code", name="uq_membership_user_society_role"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    society_id: Mapped[int] = mapped_column(ForeignKey("societies.id", ondelete="CASCADE"), index=True, nullable=False)
    role_code: Mapped[str] = mapped_column(ForeignKey("roles.code"), nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    user: Mapped[User] = relationship(back_populates="memberships")
    society: Mapped[Society] = relationship(back_populates="memberships")
    profile: Mapped[ResidentProfile | None] = relationship(back_populates="membership", uselist=False)
    flat_occupancies: Mapped[list[FlatOccupancy]] = relationship(back_populates="membership")


class SocietyRegistrationApplication(Base):
    __tablename__ = "society_registration_applications"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tracking_token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="submitted", index=True, nullable=False)
    society_name: Mapped[str] = mapped_column(String(160), nullable=False)
    slug: Mapped[str | None] = mapped_column(String(100))
    registration_number: Mapped[str | None] = mapped_column(String(120))
    contact_name: Mapped[str] = mapped_column(String(100), nullable=False)
    contact_email: Mapped[str] = mapped_column(String(254), nullable=False, index=True)
    contact_phone: Mapped[str] = mapped_column(String(40), nullable=False)
    address: Mapped[str] = mapped_column(String(300), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    region: Mapped[str] = mapped_column(String(100), nullable=False)
    country: Mapped[str] = mapped_column(String(100), nullable=False)
    postal_code: Mapped[str] = mapped_column(String(24), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    structure: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON)
    submitted_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    society_id: Mapped[int | None] = mapped_column(ForeignKey("societies.id", ondelete="SET NULL"), unique=True)
    additional_info_request: Mapped[str | None] = mapped_column(Text)
    rejection_reason: Mapped[str | None] = mapped_column(Text)
    reviewed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reviews: Mapped[list[SocietyRegistrationReview]] = relationship(back_populates="application", cascade="all, delete-orphan", order_by="SocietyRegistrationReview.created_at")


class SocietyRegistrationReview(Base):
    __tablename__ = "society_registration_reviews"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("society_registration_applications.id", ondelete="CASCADE"), index=True, nullable=False)
    reviewer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    action: Mapped[str] = mapped_column(String(40), nullable=False)
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    application: Mapped[SocietyRegistrationApplication] = relationship(back_populates="reviews")
    reviewer: Mapped[User] = relationship()


class Building(Base):
    __tablename__ = "buildings"
    __table_args__ = (UniqueConstraint("society_id", "name", name="uq_building_society_name"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    society_id: Mapped[int] = mapped_column(ForeignKey("societies.id", ondelete="CASCADE"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    code: Mapped[str | None] = mapped_column(String(40))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    society: Mapped[Society] = relationship(back_populates="buildings")
    wings: Mapped[list[Wing]] = relationship(back_populates="building", cascade="all, delete-orphan")


class Wing(Base):
    __tablename__ = "wings"
    __table_args__ = (UniqueConstraint("building_id", "name", name="uq_wing_building_name"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    building_id: Mapped[int] = mapped_column(ForeignKey("buildings.id", ondelete="CASCADE"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    code: Mapped[str | None] = mapped_column(String(40))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    building: Mapped[Building] = relationship(back_populates="wings")
    floors: Mapped[list[Floor]] = relationship(back_populates="wing", cascade="all, delete-orphan")


class Floor(Base):
    __tablename__ = "floors"
    __table_args__ = (
        UniqueConstraint("wing_id", "level_number", name="uq_floor_wing_level"),
        CheckConstraint("flat_capacity >= 0", name="ck_floor_capacity_nonnegative"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    wing_id: Mapped[int] = mapped_column(ForeignKey("wings.id", ondelete="CASCADE"), index=True, nullable=False)
    level_number: Mapped[int] = mapped_column(Integer, nullable=False)
    label: Mapped[str] = mapped_column(String(80), nullable=False)
    flat_capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    wing: Mapped[Wing] = relationship(back_populates="floors")
    flats: Mapped[list[Flat]] = relationship(back_populates="floor", cascade="all, delete-orphan")


class Flat(Base):
    __tablename__ = "flats"
    __table_args__ = (
        UniqueConstraint("floor_id", "unit_number", name="uq_flat_floor_unit"),
        Index("ix_flats_floor_active", "floor_id", "is_active"),
        CheckConstraint("max_occupants > 0", name="ck_flat_max_occupants_positive"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    floor_id: Mapped[int] = mapped_column(ForeignKey("floors.id", ondelete="CASCADE"), index=True, nullable=False)
    unit_number: Mapped[str] = mapped_column(String(40), nullable=False)
    max_occupants: Mapped[int] = mapped_column(Integer, default=8, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    floor: Mapped[Floor] = relationship(back_populates="flats")
    occupancies: Mapped[list[FlatOccupancy]] = relationship(back_populates="flat", cascade="all, delete-orphan")
    invitations: Mapped[list[ResidentInvitation]] = relationship(back_populates="flat", cascade="all, delete-orphan")


class ResidentProfile(Base):
    __tablename__ = "resident_profiles"
    __table_args__ = (UniqueConstraint("user_id", "society_id", name="uq_resident_profile_user_society"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    society_id: Mapped[int] = mapped_column(ForeignKey("societies.id", ondelete="CASCADE"), index=True, nullable=False)
    membership_id: Mapped[int] = mapped_column(ForeignKey("society_memberships.id", ondelete="CASCADE"), unique=True, nullable=False)
    phone: Mapped[str | None] = mapped_column(String(40))
    emergency_contact_name: Mapped[str | None] = mapped_column(String(100))
    emergency_contact_phone: Mapped[str | None] = mapped_column(String(40))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
    user: Mapped[User] = relationship()
    society: Mapped[Society] = relationship(back_populates="resident_profiles")
    membership: Mapped[SocietyMembership] = relationship(back_populates="profile")


class FlatOccupancy(Base):
    __tablename__ = "flat_occupancies"
    __table_args__ = (
        Index("uq_flat_occupancy_active_user", "flat_id", "user_id", unique=True, postgresql_where=text("status = 'active'"), sqlite_where=text("status = 'active'")),
        Index("ix_flat_occupancies_membership_status", "membership_id", "status"),
        CheckConstraint("occupancy_role IN ('owner','tenant','family_member')", name="ck_flat_occupancy_role"),
        CheckConstraint("status IN ('active','ended')", name="ck_flat_occupancy_status"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    flat_id: Mapped[int] = mapped_column(ForeignKey("flats.id", ondelete="CASCADE"), index=True, nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    membership_id: Mapped[int] = mapped_column(ForeignKey("society_memberships.id", ondelete="CASCADE"), nullable=False)
    occupancy_role: Mapped[str] = mapped_column(String(24), nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    authorized_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    flat: Mapped[Flat] = relationship(back_populates="occupancies")
    user: Mapped[User] = relationship(foreign_keys=[user_id])
    membership: Mapped[SocietyMembership] = relationship(back_populates="flat_occupancies")


class ResidentInvitation(Base):
    __tablename__ = "resident_invitations"
    __table_args__ = (CheckConstraint("occupancy_role IN ('owner','tenant','family_member')", name="ck_resident_invitation_role"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    society_id: Mapped[int] = mapped_column(ForeignKey("societies.id", ondelete="CASCADE"), index=True, nullable=False)
    flat_id: Mapped[int] = mapped_column(ForeignKey("flats.id", ondelete="CASCADE"), index=True, nullable=False)
    email: Mapped[str] = mapped_column(String(254), index=True, nullable=False)
    occupancy_role: Mapped[str] = mapped_column(String(24), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False)
    invited_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    accepted_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    flat: Mapped[Flat] = relationship(back_populates="invitations")


class ComplaintCategory(Base):
    __tablename__ = "complaint_categories"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Complaint(Base):
    __tablename__ = "complaints"
    __table_args__ = (
        UniqueConstraint("complaint_number", name="uq_complaint_number"),
        CheckConstraint("priority IN ('low','normal','high','urgent')", name="ck_complaint_priority"),
        CheckConstraint("status IN ('submitted','under_review','assigned','in_progress','resolved','closed','reopened')", name="ck_complaint_status"),
        Index("ix_complaints_society_status_created", "society_id", "status", "created_at"),
        Index("ix_complaints_resident_created", "resident_profile_id", "created_at"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    complaint_number: Mapped[str] = mapped_column(String(24), nullable=False)
    society_id: Mapped[int] = mapped_column(ForeignKey("societies.id", ondelete="CASCADE"), nullable=False)
    flat_id: Mapped[int] = mapped_column(ForeignKey("flats.id", ondelete="RESTRICT"), nullable=False)
    resident_profile_id: Mapped[int] = mapped_column(ForeignKey("resident_profiles.id", ondelete="RESTRICT"), nullable=False)
    category_id: Mapped[int] = mapped_column(ForeignKey("complaint_categories.id", ondelete="RESTRICT"), nullable=False)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str] = mapped_column(String(16), default="normal", nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="submitted", nullable=False)
    assigned_staff_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    assigned_staff_name: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
    society: Mapped[Society] = relationship()
    flat: Mapped[Flat] = relationship()
    resident: Mapped[ResidentProfile] = relationship()
    category: Mapped[ComplaintCategory] = relationship()
    assigned_staff: Mapped[User | None] = relationship(foreign_keys=[assigned_staff_id])
    updates: Mapped[list[ComplaintUpdate]] = relationship(back_populates="complaint", cascade="all, delete-orphan", order_by="ComplaintUpdate.created_at")
    attachments: Mapped[list[ComplaintAttachment]] = relationship(back_populates="complaint", cascade="all, delete-orphan")
    assignments: Mapped[list[ComplaintAssignment]] = relationship(back_populates="complaint", cascade="all, delete-orphan")
    resolutions: Mapped[list[ComplaintResolution]] = relationship(back_populates="complaint", cascade="all, delete-orphan", order_by="ComplaintResolution.created_at")


class ComplaintUpdate(Base):
    __tablename__ = "complaint_updates"
    __table_args__ = (CheckConstraint("kind IN ('status','comment','progress','resolution','reopen','feedback')", name="ck_complaint_update_kind"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    complaint_id: Mapped[int] = mapped_column(ForeignKey("complaints.id", ondelete="CASCADE"), index=True, nullable=False)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    from_status: Mapped[str | None] = mapped_column(String(20))
    to_status: Mapped[str | None] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    complaint: Mapped[Complaint] = relationship(back_populates="updates")
    author: Mapped[User] = relationship()


class ComplaintAttachment(Base):
    __tablename__ = "complaint_attachments"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    complaint_id: Mapped[int] = mapped_column(ForeignKey("complaints.id", ondelete="CASCADE"), index=True, nullable=False)
    uploaded_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    filename: Mapped[str] = mapped_column(String(180), nullable=False)
    content_type: Mapped[str] = mapped_column(String(80), nullable=False)
    byte_size: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    complaint: Mapped[Complaint] = relationship(back_populates="attachments")


class ComplaintAssignment(Base):
    __tablename__ = "complaint_assignments"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    complaint_id: Mapped[int] = mapped_column(ForeignKey("complaints.id", ondelete="CASCADE"), index=True, nullable=False)
    assigned_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    assigned_staff_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    assigned_staff_name: Mapped[str] = mapped_column(String(100), nullable=False)
    note: Mapped[str | None] = mapped_column(Text)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    complaint: Mapped[Complaint] = relationship(back_populates="assignments")


class ComplaintResolution(Base):
    __tablename__ = "complaint_resolutions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    complaint_id: Mapped[int] = mapped_column(ForeignKey("complaints.id", ondelete="CASCADE"), index=True, nullable=False)
    resolved_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    complaint: Mapped[Complaint] = relationship(back_populates="resolutions")
    feedback: Mapped[ComplaintFeedback | None] = relationship(back_populates="resolution", uselist=False)


class ComplaintFeedback(Base):
    __tablename__ = "complaint_feedback"
    __table_args__ = (
        UniqueConstraint("resolution_id", name="uq_complaint_feedback_resolution"),
        CheckConstraint("rating >= 1 AND rating <= 5", name="ck_complaint_feedback_rating"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    resolution_id: Mapped[int] = mapped_column(ForeignKey("complaint_resolutions.id", ondelete="CASCADE"), nullable=False)
    resident_profile_id: Mapped[int] = mapped_column(ForeignKey("resident_profiles.id", ondelete="RESTRICT"), nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    resolution: Mapped[ComplaintResolution] = relationship(back_populates="feedback")


class VisitorPass(Base):
    __tablename__ = "visitor_passes"
    __table_args__ = (
        UniqueConstraint("pass_code", name="uq_visitor_pass_code"),
        UniqueConstraint("token_hash", name="uq_visitor_pass_token_hash"),
        CheckConstraint("status IN ('approved','revoked','used')", name="ck_visitor_pass_status"),
        Index("ix_visitor_passes_society_status_expires", "society_id", "status", "expires_at"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pass_code: Mapped[str] = mapped_column(String(24), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    society_id: Mapped[int] = mapped_column(ForeignKey("societies.id", ondelete="CASCADE"), nullable=False)
    flat_id: Mapped[int] = mapped_column(ForeignKey("flats.id", ondelete="RESTRICT"), nullable=False)
    resident_profile_id: Mapped[int] = mapped_column(ForeignKey("resident_profiles.id", ondelete="RESTRICT"), nullable=False)
    visitor_name: Mapped[str] = mapped_column(String(100), nullable=False)
    visitor_phone: Mapped[str | None] = mapped_column(String(40))
    relationship_label: Mapped[str] = mapped_column(String(60), nullable=False)
    purpose: Mapped[str] = mapped_column(String(160), nullable=False)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="approved", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resident: Mapped[ResidentProfile] = relationship()
    flat: Mapped[Flat] = relationship()
    events: Mapped[list[VisitorEvent]] = relationship(back_populates="visitor_pass", cascade="all, delete-orphan")


class VisitorRequest(Base):
    __tablename__ = "visitor_requests"
    __table_args__ = (
        CheckConstraint("status IN ('pending','approved','denied','expired','revoked')", name="ck_visitor_request_status"),
        Index("ix_visitor_requests_society_status_created", "society_id", "status", "created_at"),
        Index("ix_visitor_requests_resident_status", "resident_profile_id", "status"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    request_code: Mapped[str] = mapped_column(String(24), unique=True, nullable=False)
    society_id: Mapped[int] = mapped_column(ForeignKey("societies.id", ondelete="CASCADE"), nullable=False)
    flat_id: Mapped[int] = mapped_column(ForeignKey("flats.id", ondelete="RESTRICT"), nullable=False)
    resident_profile_id: Mapped[int] = mapped_column(ForeignKey("resident_profiles.id", ondelete="RESTRICT"), nullable=False)
    requested_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    visitor_name: Mapped[str] = mapped_column(String(100), nullable=False)
    visitor_phone: Mapped[str | None] = mapped_column(String(40))
    relationship_label: Mapped[str] = mapped_column(String(60), nullable=False)
    purpose: Mapped[str] = mapped_column(String(160), nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False)
    decision_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    decision_note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    resident: Mapped[ResidentProfile] = relationship()
    flat: Mapped[Flat] = relationship()
    requested_by: Mapped[User] = relationship(foreign_keys=[requested_by_id])
    decision_by: Mapped[User | None] = relationship(foreign_keys=[decision_by_id])
    events: Mapped[list[VisitorEvent]] = relationship(back_populates="visitor_request", cascade="all, delete-orphan")


class VisitorAuthorization(Base):
    __tablename__ = "visitor_authorizations"
    __table_args__ = (
        UniqueConstraint("token_hash", name="uq_visitor_authorization_token_hash"),
        CheckConstraint("status IN ('active','revoked')", name="ck_visitor_authorization_status"),
        Index("ix_visitor_authorizations_society_status_until", "society_id", "status", "valid_until"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    authorization_code: Mapped[str] = mapped_column(String(24), unique=True, nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    society_id: Mapped[int] = mapped_column(ForeignKey("societies.id", ondelete="CASCADE"), nullable=False)
    flat_id: Mapped[int] = mapped_column(ForeignKey("flats.id", ondelete="RESTRICT"), nullable=False)
    resident_profile_id: Mapped[int] = mapped_column(ForeignKey("resident_profiles.id", ondelete="RESTRICT"), nullable=False)
    visitor_name: Mapped[str] = mapped_column(String(100), nullable=False)
    visitor_phone: Mapped[str | None] = mapped_column(String(40))
    relationship_label: Mapped[str] = mapped_column(String(60), nullable=False)
    purpose: Mapped[str] = mapped_column(String(160), nullable=False)
    valid_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    valid_until: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resident: Mapped[ResidentProfile] = relationship()
    flat: Mapped[Flat] = relationship()
    events: Mapped[list[VisitorEvent]] = relationship(back_populates="authorization", cascade="all, delete-orphan")


class VisitorEvent(Base):
    __tablename__ = "visitor_events"
    __table_args__ = (
        CheckConstraint("event_type IN ('entry','exit')", name="ck_visitor_event_type"),
        CheckConstraint("(visitor_pass_id IS NOT NULL AND visitor_request_id IS NULL AND authorization_id IS NULL) OR (visitor_pass_id IS NULL AND visitor_request_id IS NOT NULL AND authorization_id IS NULL) OR (visitor_pass_id IS NULL AND visitor_request_id IS NULL AND authorization_id IS NOT NULL)", name="ck_visitor_event_source"),
        CheckConstraint("(authorization_id IS NULL AND visit_cycle IS NULL) OR (authorization_id IS NOT NULL AND visit_cycle IS NOT NULL)", name="ck_visitor_event_cycle"),
        Index("uq_visitor_pass_event_once", "visitor_pass_id", "event_type", unique=True, postgresql_where=text("visitor_pass_id IS NOT NULL"), sqlite_where=text("visitor_pass_id IS NOT NULL")),
        Index("uq_visitor_request_event_once", "visitor_request_id", "event_type", unique=True, postgresql_where=text("visitor_request_id IS NOT NULL"), sqlite_where=text("visitor_request_id IS NOT NULL")),
        Index("uq_visitor_authorization_cycle_event", "authorization_id", "visit_cycle", "event_type", unique=True, postgresql_where=text("authorization_id IS NOT NULL"), sqlite_where=text("authorization_id IS NOT NULL")),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    society_id: Mapped[int] = mapped_column(ForeignKey("societies.id", ondelete="CASCADE"), nullable=False)
    flat_id: Mapped[int] = mapped_column(ForeignKey("flats.id", ondelete="RESTRICT"), nullable=False)
    visitor_pass_id: Mapped[int | None] = mapped_column(ForeignKey("visitor_passes.id", ondelete="CASCADE"))
    visitor_request_id: Mapped[int | None] = mapped_column(ForeignKey("visitor_requests.id", ondelete="CASCADE"))
    authorization_id: Mapped[int | None] = mapped_column(ForeignKey("visitor_authorizations.id", ondelete="CASCADE"))
    visit_cycle: Mapped[str | None] = mapped_column(String(36))
    event_type: Mapped[str] = mapped_column(String(8), nullable=False)
    visitor_name: Mapped[str] = mapped_column(String(100), nullable=False)
    verified_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    visitor_pass: Mapped[VisitorPass | None] = relationship(back_populates="events")
    visitor_request: Mapped[VisitorRequest | None] = relationship(back_populates="events")
    authorization: Mapped[VisitorAuthorization | None] = relationship(back_populates="events")
    verified_by: Mapped[User] = relationship()


class AuthSession(Base):
    __tablename__ = "auth_sessions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    role_code: Mapped[str] = mapped_column(ForeignKey("roles.code"), nullable=False)
    society_id: Mapped[int | None] = mapped_column(ForeignKey("societies.id", ondelete="CASCADE"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    refresh_tokens: Mapped[list[RefreshToken]] = relationship(back_populates="session", cascade="all, delete-orphan")


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("auth_sessions.id", ondelete="CASCADE"), index=True, nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    replaced_by_hash: Mapped[str | None] = mapped_column(String(64))
    session: Mapped[AuthSession] = relationship(back_populates="refresh_tokens")


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ResidentState(Base):
    __tablename__ = "resident_state"
    resident_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    state_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value_json: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[str] = mapped_column(String(40), nullable=False)
