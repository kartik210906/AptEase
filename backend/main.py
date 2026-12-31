"""AptEase FastAPI API with signed access tokens and role-scoped sessions."""

from __future__ import annotations

import hashlib
import os
import re
import secrets
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

import jwt
from alembic import command
from alembic.config import Config
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from fastapi import Cookie, Depends, FastAPI, File, Form, Header, HTTPException, Response, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .database import DATABASE_URL, ROOT, get_db
from .models import (
    AuthSession, Building, Complaint, ComplaintAssignment, ComplaintAttachment, ComplaintCategory,
    ComplaintFeedback, ComplaintResolution, ComplaintUpdate, Flat, FlatOccupancy, Floor, PasswordResetToken, RefreshToken,
    ResidentInvitation, ResidentProfile, ResidentState, Role, Society,
    SocietyMembership, SocietyRegistrationApplication, SocietyRegistrationReview,
    User, UserRole, VisitorAuthorization, VisitorEvent, VisitorPass, VisitorRequest, Wing, utcnow,
)

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
ACCESS_MINUTES = int(os.getenv("APTEASE_ACCESS_TOKEN_MINUTES", "15"))
REFRESH_DAYS = int(os.getenv("APTEASE_REFRESH_TOKEN_DAYS", "30"))
RESET_MINUTES = int(os.getenv("APTEASE_RESET_TOKEN_MINUTES", "30"))
JWT_ISSUER = "aptease-api"
JWT_AUDIENCE = "aptease-web"
JWT_SECRET = os.getenv("APTEASE_JWT_SECRET", "local-dev-only-change-this-aptease-secret-32-bytes-minimum")
if os.getenv("APTEASE_ENV", "development").lower() == "production" and len(JWT_SECRET) < 32:
    raise RuntimeError("APTEASE_JWT_SECRET must contain at least 32 characters in production.")
password_hasher = PasswordHasher()

@asynccontextmanager
async def lifespan(_app: FastAPI):
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", DATABASE_URL.replace("%", "%%"))
    command.upgrade(cfg, "head")
    yield


app = FastAPI(title="AptEase API", version="0.3.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:4173", "http://127.0.0.1:4173"],
    allow_origin_regex=r"^https?://10(?:\.\d{1,3}){3}:(?:5173|4173)$",
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Resident-Id", "X-Application-Token"],
)


class RegisterInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)
    role: Literal["resident", "society_admin"]
    society_id: int | None = Field(default=None, gt=0)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        value = value.lower()
        if not EMAIL_RE.fullmatch(value):
            raise ValueError("Enter a valid email address.")
        return value


class LoginInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)
    role: Literal["resident", "society_admin", "super_admin"]
    society_id: int | None = Field(default=None, gt=0)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        value = value.lower()
        if not EMAIL_RE.fullmatch(value):
            raise ValueError("Enter a valid email address.")
        return value


class ForgotPasswordInput(BaseModel):
    email: str = Field(min_length=3, max_length=254)


class ResetPasswordInput(BaseModel):
    token: str = Field(min_length=32, max_length=200)
    password: str = Field(min_length=8, max_length=128)


class SocietyInput(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    slug: str = Field(min_length=2, max_length=100, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class MembershipInput(BaseModel):
    user_id: int = Field(gt=0)
    role: Literal["resident", "society_admin"]


class ApplicationFloorInput(BaseModel):
    level_number: int = Field(ge=-5, le=250)
    label: str = Field(min_length=1, max_length=80)
    flat_capacity: int = Field(ge=0, le=1000)
    unit_numbers: list[str] = Field(default_factory=list, max_length=1000)

    @field_validator("unit_numbers")
    @classmethod
    def unique_units(cls, values: list[str]) -> list[str]:
        normalized = [value.strip() for value in values]
        if any(not value for value in normalized) or len({value.casefold() for value in normalized}) != len(normalized):
            raise ValueError("Flat unit numbers must be non-empty and unique within each floor.")
        return normalized

    @model_validator(mode="after")
    def capacity_covers_units(self):
        if len(self.unit_numbers) > self.flat_capacity:
            raise ValueError("Configured unit numbers cannot exceed the floor's flat capacity.")
        return self


class ApplicationWingInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    code: str | None = Field(default=None, max_length=40)
    floors: list[ApplicationFloorInput] = Field(default_factory=list, max_length=251)


class ApplicationBuildingInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    code: str | None = Field(default=None, max_length=40)
    wings: list[ApplicationWingInput] = Field(default_factory=list, max_length=100)


class SocietyApplicationCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    society_name: str = Field(min_length=2, max_length=160)
    slug: str | None = Field(default=None, min_length=2, max_length=100, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    registration_number: str | None = Field(default=None, max_length=120)
    contact_name: str = Field(min_length=2, max_length=100)
    contact_email: str = Field(min_length=3, max_length=254)
    contact_phone: str = Field(min_length=5, max_length=40)
    address: str = Field(min_length=4, max_length=300)
    city: str = Field(min_length=2, max_length=100)
    region: str = Field(min_length=2, max_length=100)
    country: str = Field(min_length=2, max_length=100)
    postal_code: str = Field(min_length=2, max_length=24)
    description: str | None = Field(default=None, max_length=2000)
    structure: list[ApplicationBuildingInput] = Field(default_factory=list, max_length=100)
    save_as_draft: bool = False

    @field_validator("contact_email")
    @classmethod
    def valid_contact_email(cls, value: str) -> str:
        value = value.lower()
        if not EMAIL_RE.fullmatch(value):
            raise ValueError("Enter a valid contact email address.")
        return value


class SocietyApplicationUpdate(BaseModel):
    society_name: str | None = Field(default=None, min_length=2, max_length=160)
    contact_name: str | None = Field(default=None, min_length=2, max_length=100)
    contact_phone: str | None = Field(default=None, min_length=5, max_length=40)
    address: str | None = Field(default=None, min_length=4, max_length=300)
    city: str | None = Field(default=None, min_length=2, max_length=100)
    region: str | None = Field(default=None, min_length=2, max_length=100)
    country: str | None = Field(default=None, min_length=2, max_length=100)
    postal_code: str | None = Field(default=None, min_length=2, max_length=24)
    description: str | None = Field(default=None, max_length=2000)
    structure: list[ApplicationBuildingInput] | None = Field(default=None, max_length=100)


class ApplicationReviewInput(BaseModel):
    action: Literal["under_review", "additional_info_required", "approved", "rejected"]
    note: str | None = Field(default=None, min_length=3, max_length=2000)


class ApplicationReviewOut(BaseModel):
    action: str
    note: str | None
    created_at: datetime
    reviewer_name: str


class SocietyApplicationOut(BaseModel):
    id: int
    status: str
    society_name: str
    slug: str | None
    registration_number: str | None
    contact_name: str
    contact_email: str
    contact_phone: str
    address: str
    city: str
    region: str
    country: str
    postal_code: str
    description: str | None
    structure: list[ApplicationBuildingInput]
    society_id: int | None
    additional_info_request: str | None
    rejection_reason: str | None
    created_at: datetime
    updated_at: datetime
    submitted_at: datetime | None
    reviewed_at: datetime | None
    reviews: list[ApplicationReviewOut]


class SocietyApplicationSubmitOut(SocietyApplicationOut):
    tracking_token: str


class SocietySummaryOut(BaseModel):
    id: int
    name: str
    slug: str
    status: str


class BuildingCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    code: str | None = Field(default=None, max_length=40)


class BuildingUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    code: str | None = Field(default=None, max_length=40)
    is_active: bool | None = None


class WingCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    code: str | None = Field(default=None, max_length=40)


class WingUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    code: str | None = Field(default=None, max_length=40)
    is_active: bool | None = None


class FloorCreate(BaseModel):
    level_number: int = Field(ge=-5, le=250)
    label: str = Field(min_length=1, max_length=80)
    flat_capacity: int = Field(ge=0, le=1000)


class FloorUpdate(BaseModel):
    label: str | None = Field(default=None, min_length=1, max_length=80)
    flat_capacity: int | None = Field(default=None, ge=0, le=1000)
    is_active: bool | None = None


class FlatCreate(BaseModel):
    unit_number: str = Field(min_length=1, max_length=40)
    max_occupants: int = Field(default=8, ge=1, le=50)


class FlatUpdate(BaseModel):
    unit_number: str | None = Field(default=None, min_length=1, max_length=40)
    max_occupants: int | None = Field(default=None, ge=1, le=50)
    is_active: bool | None = None


class ResidentCreate(BaseModel):
    user_id: int = Field(gt=0)
    phone: str | None = Field(default=None, max_length=40)
    emergency_contact_name: str | None = Field(default=None, max_length=100)
    emergency_contact_phone: str | None = Field(default=None, max_length=40)


class ResidentProfileUpdate(BaseModel):
    phone: str | None = Field(default=None, max_length=40)
    emergency_contact_name: str | None = Field(default=None, max_length=100)
    emergency_contact_phone: str | None = Field(default=None, max_length=40)


class MembershipUpdate(BaseModel):
    status: Literal["pending", "active", "revoked"]


class OccupantCreate(BaseModel):
    user_id: int = Field(gt=0)
    occupancy_role: Literal["owner", "tenant", "family_member"]


class InvitationCreate(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    occupancy_role: Literal["owner", "tenant", "family_member"]

    @field_validator("email")
    @classmethod
    def valid_email(cls, value: str) -> str:
        value = value.strip().lower()
        if not EMAIL_RE.fullmatch(value):
            raise ValueError("Enter a valid email address.")
        return value


class InvitationAccept(BaseModel):
    token: str = Field(min_length=32, max_length=200)


class BuildingOut(BaseModel):
    id: int
    society_id: int
    name: str
    code: str | None
    is_active: bool


class WingOut(BaseModel):
    id: int
    building_id: int
    name: str
    code: str | None
    is_active: bool


class FloorOut(BaseModel):
    id: int
    wing_id: int
    level_number: int
    label: str
    flat_capacity: int
    active_flat_count: int
    is_active: bool


class FlatOut(BaseModel):
    id: int
    floor_id: int
    unit_number: str
    max_occupants: int
    occupant_count: int
    is_occupied: bool
    is_active: bool


class OccupantOut(BaseModel):
    id: int
    user_id: int
    name: str
    email: str
    occupancy_role: str
    status: str
    starts_at: datetime
    ends_at: datetime | None


class ResidentOut(BaseModel):
    id: int
    user_id: int
    society_id: int
    name: str
    email: str
    phone: str | None
    emergency_contact_name: str | None
    emergency_contact_phone: str | None
    membership_id: int
    membership_status: str


class OccupancySummaryOut(BaseModel):
    society_id: int
    configured_flat_capacity: int
    total_flats: int
    occupied_flats: int
    vacant_flats: int


class InvitationOut(BaseModel):
    id: int
    flat_id: int
    email: str
    occupancy_role: str
    status: str
    expires_at: datetime
    invitation_token: str | None = None


class InviteAcceptOut(BaseModel):
    invitation_id: int
    flat_id: int
    society_id: int
    resident_profile_id: int
    occupancy_id: int
    occupancy_role: str
    status: str


class ComplaintCategoryOut(BaseModel):
    id: int
    name: str
    slug: str


class ComplaintCreate(BaseModel):
    flat_id: int = Field(gt=0)
    category_id: int = Field(gt=0)
    title: str = Field(min_length=4, max_length=120)
    description: str = Field(min_length=10, max_length=5000)

    @field_validator("title", "description")
    @classmethod
    def trim_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field cannot be blank.")
        return value


class ComplaintCommentInput(BaseModel):
    body: str = Field(min_length=1, max_length=4000)

    @field_validator("body")
    @classmethod
    def comment_not_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Comment cannot be blank.")
        return value


class ComplaintAssignmentInput(BaseModel):
    assigned_staff_id: int | None = Field(default=None, gt=0)
    assigned_staff_name: str | None = Field(default=None, min_length=2, max_length=100)
    note: str | None = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def has_assignee(self):
        if self.assigned_staff_id is None and not self.assigned_staff_name:
            raise ValueError("Provide a staff account or a staff name.")
        return self


class ComplaintPriorityInput(BaseModel):
    priority: Literal["low", "normal", "high", "urgent"]


class ComplaintStatusInput(BaseModel):
    status: Literal["under_review", "assigned", "in_progress", "resolved", "closed", "reopened"]
    note: str | None = Field(default=None, max_length=2000)


class ComplaintResolveInput(BaseModel):
    summary: str = Field(min_length=5, max_length=5000)


class ComplaintReopenInput(BaseModel):
    reason: str = Field(min_length=5, max_length=2000)


class ComplaintFeedbackInput(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=2000)


class ComplaintUpdateOut(BaseModel):
    id: int
    kind: str
    body: str
    from_status: str | None
    to_status: str | None
    created_at: datetime
    author_name: str


class ComplaintAttachmentOut(BaseModel):
    id: int
    filename: str
    content_type: str
    byte_size: int
    created_at: datetime


class ComplaintResolutionOut(BaseModel):
    id: int
    summary: str
    status: str
    created_at: datetime
    accepted_at: datetime | None
    feedback_rating: int | None = None


class ComplaintOut(BaseModel):
    id: int
    complaint_number: str
    society_id: int
    flat_id: int
    flat_label: str
    resident_profile_id: int
    resident_name: str
    category_id: int
    category: str
    title: str
    description: str
    priority: str
    status: str
    assigned_staff_id: int | None
    assigned_staff_name: str | None
    created_at: datetime
    updated_at: datetime
    updates: list[ComplaintUpdateOut]
    attachments: list[ComplaintAttachmentOut]
    resolutions: list[ComplaintResolutionOut]


class ComplaintStatsOut(BaseModel):
    total: int
    submitted: int
    under_review: int
    assigned: int
    in_progress: int
    resolved: int
    closed: int
    reopened: int
    urgent_open: int


class VisitorPassCreate(BaseModel):
    flat_id: int = Field(gt=0)
    visitor_name: str = Field(min_length=2, max_length=100)
    visitor_phone: str | None = Field(default=None, max_length=40)
    relationship_label: str = Field(min_length=2, max_length=60)
    purpose: str = Field(min_length=2, max_length=160)
    visit_at: datetime
    valid_minutes: int = Field(default=240, ge=30, le=1440)


class VisitorAuthorizationCreate(BaseModel):
    flat_id: int = Field(gt=0)
    visitor_name: str = Field(min_length=2, max_length=100)
    visitor_phone: str | None = Field(default=None, max_length=40)
    relationship_label: str = Field(min_length=2, max_length=60)
    purpose: str = Field(min_length=2, max_length=160)
    valid_from: datetime
    valid_until: datetime

    @model_validator(mode="after")
    def valid_period(self):
        if _as_utc(self.valid_until) <= _as_utc(self.valid_from):
            raise ValueError("Authorization end time must be after its start time.")
        if _as_utc(self.valid_until) - _as_utc(self.valid_from) > timedelta(days=366):
            raise ValueError("Recurring authorization cannot exceed 366 days.")
        return self


class VisitorRequestCreate(BaseModel):
    flat_id: int = Field(gt=0)
    resident_profile_id: int = Field(gt=0)
    visitor_name: str = Field(min_length=2, max_length=100)
    visitor_phone: str | None = Field(default=None, max_length=40)
    relationship_label: str = Field(min_length=2, max_length=60)
    purpose: str = Field(min_length=2, max_length=160)


class VisitorDecisionInput(BaseModel):
    decision: Literal["approve", "deny"]
    note: str | None = Field(default=None, max_length=1000)


class VisitorVerifyInput(BaseModel):
    credential: str | None = Field(default=None, min_length=20, max_length=200)
    request_id: int | None = Field(default=None, gt=0)
    event_type: Literal["entry", "exit"]

    @model_validator(mode="after")
    def exactly_one_credential(self):
        if (self.credential is None) == (self.request_id is None):
            raise ValueError("Provide either a QR credential or an approved walk-in request ID.")
        return self


class VisitorPassOut(BaseModel):
    id: int
    pass_code: str
    society_id: int
    flat_id: int
    flat_label: str
    resident_name: str
    visitor_name: str
    visitor_phone: str | None
    relationship_label: str
    purpose: str
    starts_at: datetime
    expires_at: datetime
    status: str
    created_at: datetime
    entry_at: datetime | None
    exit_at: datetime | None
    qr_payload: str | None = None
    qr_svg: str | None = None


class VisitorAuthorizationOut(BaseModel):
    id: int
    authorization_code: str
    society_id: int
    flat_id: int
    flat_label: str
    resident_name: str
    visitor_name: str
    visitor_phone: str | None
    relationship_label: str
    purpose: str
    valid_from: datetime
    valid_until: datetime
    status: str
    created_at: datetime
    qr_payload: str | None = None
    qr_svg: str | None = None


class VisitorRequestOut(BaseModel):
    id: int
    request_code: str
    society_id: int
    flat_id: int
    flat_label: str
    resident_profile_id: int
    resident_name: str
    requested_by_name: str
    visitor_name: str
    visitor_phone: str | None
    relationship_label: str
    purpose: str
    status: str
    decision_by_name: str | None
    decision_note: str | None
    created_at: datetime
    decided_at: datetime | None
    expires_at: datetime
    entry_at: datetime | None
    exit_at: datetime | None


class VisitorEventOut(BaseModel):
    id: int
    society_id: int
    flat_id: int
    flat_label: str
    visitor_name: str
    event_type: str
    occurred_at: datetime
    verified_by_name: str
    visit_cycle: str | None


def _hash_secret(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def _is_expired(value: datetime) -> bool:
    return _as_utc(value) <= datetime.now(timezone.utc)


def _new_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def _user_roles(db: Session, user_id: int) -> set[str]:
    return set(db.scalars(select(UserRole.role_code).where(UserRole.user_id == user_id)).all())


def _public_user(db: Session, user: User, role: str | None = None, society_id: int | None = None) -> dict[str, Any]:
    memberships = db.scalars(select(SocietyMembership).where(SocietyMembership.user_id == user.id, SocietyMembership.status == "active")).all()
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": role,
        "roles": sorted(_user_roles(db, user.id)),
        "society_id": society_id,
        "societies": [{"id": m.society_id, "name": m.society.name, "role": m.role_code} for m in memberships],
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


def _make_access_token(auth_session: AuthSession) -> str:
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=ACCESS_MINUTES)
    claims = {
        "sub": str(auth_session.user_id),
        "sid": auth_session.id,
        "role": auth_session.role_code,
        "society_id": auth_session.society_id,
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE,
        "iat": now,
        "exp": expires,
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(claims, JWT_SECRET, algorithm="HS256")


def _set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        "aptease_refresh", token,
        httponly=True,
        secure=os.getenv("APTEASE_ENV", "development").lower() == "production",
        samesite="lax",
        max_age=REFRESH_DAYS * 86400,
        path="/api/auth",
    )


def _new_auth_session(db: Session, user: User, role: str, society_id: int | None) -> tuple[AuthSession, str]:
    now = utcnow()
    auth_session = AuthSession(id=str(uuid.uuid4()), user_id=user.id, role_code=role, society_id=society_id, created_at=now, expires_at=now + timedelta(days=REFRESH_DAYS))
    refresh = _new_refresh_token()
    db.add(auth_session)
    db.flush()
    db.add(RefreshToken(session_id=auth_session.id, token_hash=_hash_secret(refresh), created_at=now, expires_at=auth_session.expires_at))
    return auth_session, refresh


def _session_response(db: Session, user: User, auth_session: AuthSession, refresh: str, response: Response) -> dict[str, Any]:
    _set_refresh_cookie(response, refresh)
    return {"access_token": _make_access_token(auth_session), "token_type": "bearer", "expires_in": ACCESS_MINUTES * 60, "user": _public_user(db, user, auth_session.role_code, auth_session.society_id)}


def _verify_password(raw: str, encoded: str) -> tuple[bool, bool]:
    """Return (valid, needs_rehash); only legacy migration hashes use PBKDF2."""
    if encoded.startswith("$argon2"):
        try:
            valid = password_hasher.verify(encoded, raw)
            return valid, password_hasher.check_needs_rehash(encoded)
        except (VerifyMismatchError, InvalidHashError):
            return False, False
    if encoded.startswith("pbkdf2_sha256$"):
        try:
            _, rounds, salt_hex, expected_hex = encoded.split("$", 3)
            actual = hashlib.pbkdf2_hmac("sha256", raw.encode(), bytes.fromhex(salt_hex), int(rounds)).hex()
            return secrets.compare_digest(actual, expected_hex), True
        except (ValueError, TypeError):
            return False, False
    return False, False


def _verify_membership(db: Session, user_id: int, society_id: int, role: str) -> SocietyMembership | None:
    return db.scalar(select(SocietyMembership).where(
        SocietyMembership.user_id == user_id,
        SocietyMembership.society_id == society_id,
        SocietyMembership.role_code == role,
        SocietyMembership.status == "active",
    ))


def _resolve_society(db: Session, user: User, role: str, requested_id: int | None) -> int | None:
    if role == "super_admin":
        if requested_id is not None:
            raise HTTPException(status_code=400, detail="Super Admin sessions are platform-wide and do not select a society.")
        return None
    memberships = db.scalars(select(SocietyMembership).where(
        SocietyMembership.user_id == user.id,
        SocietyMembership.role_code == role,
        SocietyMembership.status == "active",
    )).all()
    if requested_id is not None:
        if not any(m.society_id == requested_id for m in memberships):
            raise HTTPException(status_code=403, detail="You do not have an active membership for that society.")
        return requested_id
    if len(memberships) == 1:
        return memberships[0].society_id
    if len(memberships) > 1:
        raise HTTPException(status_code=400, detail="Choose a society for this session.")
    if role == "society_admin":
        raise HTTPException(status_code=403, detail="This Society Admin account has no approved society membership.")
    return None


def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    scheme, _, token = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status_code=401, detail="Log in to continue.")
    try:
        claims = jwt.decode(token, JWT_SECRET, algorithms=["HS256"], issuer=JWT_ISSUER, audience=JWT_AUDIENCE, options={"require": ["exp", "iat", "sub", "sid", "role"]})
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(status_code=401, detail="Your access token has expired. Refresh your session.") from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status_code=401, detail="Your access token is invalid.") from exc
    auth_session = db.get(AuthSession, claims["sid"])
    user = db.get(User, int(claims["sub"]))
    now = utcnow()
    if not auth_session or not user or user.disabled_at is not None or auth_session.revoked_at or _is_expired(auth_session.expires_at):
        raise HTTPException(status_code=401, detail="Your session is no longer active.")
    if auth_session.user_id != user.id or auth_session.role_code != claims["role"] or auth_session.society_id != claims.get("society_id"):
        raise HTTPException(status_code=401, detail="Your session claims are invalid.")
    if auth_session.role_code not in _user_roles(db, user.id):
        raise HTTPException(status_code=403, detail="Your account no longer has this role.")
    if auth_session.society_id is not None and not _verify_membership(db, user.id, auth_session.society_id, auth_session.role_code):
        raise HTTPException(status_code=403, detail="Your society membership is no longer active.")
    return _public_user(db, user, auth_session.role_code, auth_session.society_id) | {"session_id": auth_session.id}


def get_optional_user(authorization: str | None = Header(default=None), db: Session = Depends(get_db)) -> dict[str, Any] | None:
    return get_current_user(authorization, db) if authorization else None


def require_roles(*allowed: str):
    def dependency(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
        if user["role"] not in allowed:
            raise HTTPException(status_code=403, detail="Your role cannot access this resource.")
        return user
    return dependency


def require_society_access(society_id: int, user: dict[str, Any], db: Session) -> None:
    if user["role"] == "super_admin":
        return
    if user["role"] != "society_admin" or user["society_id"] != society_id:
        raise HTTPException(status_code=403, detail="Society administrators can access only their own society.")
    if not _verify_membership(db, user["id"], society_id, "society_admin"):
        raise HTTPException(status_code=403, detail="An active society membership is required.")


def _require_role_assignment(db: Session, user_id: int, role: str) -> None:
    if not db.get(UserRole, (user_id, role)):
        db.add(UserRole(user_id=user_id, role_code=role))


@app.get("/api/health")
def health() -> dict[str, str]:
    database = "postgresql" if DATABASE_URL.startswith(("postgresql", "postgres")) else "sqlite" if DATABASE_URL.startswith("sqlite") else "sqlalchemy"
    return {"status": "ok", "database": database}


@app.post("/api/auth/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterInput, response: Response, db: Session = Depends(get_db)) -> dict[str, Any]:
    if db.scalar(select(User.id).where(User.email == payload.email)) is not None:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    society = None
    if payload.society_id is not None:
        society = db.get(Society, payload.society_id)
        if not society:
            raise HTTPException(status_code=404, detail="That society was not found.")
    if payload.role == "society_admin" and society is None:
        raise HTTPException(status_code=422, detail="Society Admin registration requires a valid society ID.")
    user = User(name=payload.name, email=payload.email, password_hash=password_hasher.hash(payload.password), created_at=utcnow())
    db.add(user)
    db.flush()
    _require_role_assignment(db, user.id, payload.role)
    if society:
        db.add(SocietyMembership(user_id=user.id, society_id=society.id, role_code=payload.role, status="pending", created_at=utcnow()))
    db.flush()
    if payload.role == "society_admin":
        db.commit()
        response.delete_cookie("aptease_refresh", path="/api/auth", httponly=True, samesite="lax")
        return {"user": _public_user(db, user), "pending_approval": True, "message": "Your Society Admin request is pending approval by an AptEase Super Admin."}
    auth_session, refresh = _new_auth_session(db, user, "resident", None)
    db.commit()
    return _session_response(db, user, auth_session, refresh, response) | {"pending_membership": bool(society)}


@app.post("/api/auth/login")
def login(payload: LoginInput, response: Response, db: Session = Depends(get_db)) -> dict[str, Any]:
    user = db.scalar(select(User).where(User.email == payload.email))
    if not user or user.disabled_at is not None:
        raise HTTPException(status_code=401, detail="Email, password, or account type is incorrect.")
    valid, needs_rehash = _verify_password(payload.password, user.password_hash)
    if not valid or payload.role not in _user_roles(db, user.id):
        raise HTTPException(status_code=401, detail="Email, password, or account type is incorrect.")
    society_id = _resolve_society(db, user, payload.role, payload.society_id)
    if needs_rehash:
        user.password_hash = password_hasher.hash(payload.password)
    auth_session, refresh = _new_auth_session(db, user, payload.role, society_id)
    db.commit()
    return _session_response(db, user, auth_session, refresh, response)


@app.post("/api/auth/refresh")
def refresh(response: Response, aptease_refresh: str | None = Cookie(default=None), db: Session = Depends(get_db)) -> dict[str, Any]:
    if not aptease_refresh:
        raise HTTPException(status_code=401, detail="Refresh session is missing. Log in again.")
    token_hash = _hash_secret(aptease_refresh)
    record = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
    if not record:
        raise HTTPException(status_code=401, detail="Refresh session is invalid. Log in again.")
    auth_session = db.get(AuthSession, record.session_id)
    now = utcnow()
    if record.revoked_at is not None:
        if auth_session and auth_session.revoked_at is None:
            auth_session.revoked_at = now
            for sibling in auth_session.refresh_tokens:
                if sibling.revoked_at is None:
                    sibling.revoked_at = now
            db.commit()
        raise HTTPException(status_code=401, detail="Refresh token reuse was detected. Log in again.")
    if not auth_session or auth_session.revoked_at or _is_expired(record.expires_at) or _is_expired(auth_session.expires_at):
        raise HTTPException(status_code=401, detail="Refresh session has expired. Log in again.")
    user = db.get(User, auth_session.user_id)
    if not user or user.disabled_at is not None or auth_session.role_code not in _user_roles(db, user.id):
        raise HTTPException(status_code=401, detail="This account can no longer refresh the session.")
    if auth_session.society_id is not None and not _verify_membership(db, user.id, auth_session.society_id, auth_session.role_code):
        auth_session.revoked_at = now
        db.commit()
        raise HTTPException(status_code=403, detail="Your society membership is no longer active.")
    new_refresh = _new_refresh_token()
    new_hash = _hash_secret(new_refresh)
    record.revoked_at = now
    record.replaced_by_hash = new_hash
    db.add(RefreshToken(session_id=auth_session.id, token_hash=new_hash, created_at=now, expires_at=auth_session.expires_at))
    db.commit()
    return _session_response(db, user, auth_session, new_refresh, response)


@app.post("/api/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    authorization: str | None = Header(default=None),
    aptease_refresh: str | None = Cookie(default=None),
    db: Session = Depends(get_db),
) -> None:
    session_id = None
    scheme, _, access = (authorization or "").partition(" ")
    if scheme.lower() == "bearer" and access:
        try:
            claims = jwt.decode(access, JWT_SECRET, algorithms=["HS256"], issuer=JWT_ISSUER, audience=JWT_AUDIENCE, options={"verify_exp": False})
            session_id = claims.get("sid")
        except jwt.InvalidTokenError:
            pass
    if aptease_refresh:
        record = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == _hash_secret(aptease_refresh)))
        if record:
            session_id = record.session_id
    if session_id:
        auth_session = db.get(AuthSession, session_id)
        if auth_session and auth_session.revoked_at is None:
            auth_session.revoked_at = utcnow()
            for refresh_token in auth_session.refresh_tokens:
                if refresh_token.revoked_at is None:
                    refresh_token.revoked_at = auth_session.revoked_at
            db.commit()
    response.delete_cookie("aptease_refresh", path="/api/auth", httponly=True, samesite="lax")


@app.get("/api/auth/me")
def me(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    return {key: value for key, value in user.items() if key != "session_id"}


@app.post("/api/auth/forgot-password")
def forgot_password(payload: ForgotPasswordInput, db: Session = Depends(get_db)) -> dict[str, Any]:
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    result: dict[str, Any] = {"message": "If an account matches that email, password reset instructions are ready."}
    if not user or user.disabled_at is not None:
        return result
    now = utcnow()
    old_tokens = db.scalars(select(PasswordResetToken).where(PasswordResetToken.user_id == user.id, PasswordResetToken.used_at.is_(None))).all()
    for old_token in old_tokens:
        old_token.used_at = now
    raw_token = secrets.token_urlsafe(40)
    db.add(PasswordResetToken(user_id=user.id, token_hash=_hash_secret(raw_token), created_at=now, expires_at=now + timedelta(minutes=RESET_MINUTES)))
    db.commit()
    if os.getenv("APTEASE_EXPOSE_RESET_TOKEN", "true").lower() in {"1", "true", "yes"} and os.getenv("APTEASE_ENV", "development").lower() != "production":
        result["reset_token"] = raw_token
        result["delivery"] = "development_only"
    return result


@app.post("/api/auth/reset-password")
def reset_password(payload: ResetPasswordInput, db: Session = Depends(get_db)) -> dict[str, str]:
    token = db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == _hash_secret(payload.token)))
    now = utcnow()
    if not token or token.used_at is not None or _is_expired(token.expires_at):
        raise HTTPException(status_code=400, detail="Password reset token is invalid or expired.")
    user = db.get(User, token.user_id)
    if not user or user.disabled_at is not None:
        raise HTTPException(status_code=400, detail="Password reset token is invalid or expired.")
    user.password_hash = password_hasher.hash(payload.password)
    token.used_at = now
    sessions = db.scalars(select(AuthSession).where(AuthSession.user_id == user.id, AuthSession.revoked_at.is_(None))).all()
    for auth_session in sessions:
        auth_session.revoked_at = now
        for refresh_token in auth_session.refresh_tokens:
            if refresh_token.revoked_at is None:
                refresh_token.revoked_at = now
    db.commit()
    return {"message": "Password updated. Log in with your new password."}


RESIDENT_STATE_KEYS = {"complaints", "visitors", "maintenance-records", "maintenance-paid", "amenities", "community", "ai", "documents"}


class ResidentStateInput(BaseModel):
    value: Any


def require_resident(user: dict[str, Any] = Depends(require_roles("resident"))) -> dict[str, Any]:
    return user


def _resident_state_key(module: str) -> str:
    if module not in RESIDENT_STATE_KEYS:
        raise HTTPException(status_code=404, detail="Resident module was not found.")
    return module


@app.get("/api/resident/state/{module}")
def get_resident_state(module: str, user: dict[str, Any] = Depends(require_resident), db: Session = Depends(get_db)) -> dict[str, Any]:
    key = _resident_state_key(module)
    owner = f"account:{user['id']}"
    row = db.get(ResidentState, (owner, key))
    import json
    return {"module": key, "value": None if row is None else json.loads(row.value_json), "updated_at": None if row is None else row.updated_at}


@app.put("/api/resident/state/{module}")
def put_resident_state(module: str, payload: ResidentStateInput, user: dict[str, Any] = Depends(require_resident), db: Session = Depends(get_db)) -> dict[str, Any]:
    import json
    key = _resident_state_key(module)
    value_json = json.dumps(payload.value, ensure_ascii=False, separators=(",", ":"))
    if len(value_json.encode("utf-8")) > 1_000_000:
        raise HTTPException(status_code=413, detail="Resident module data is larger than the 1 MB limit.")
    owner = f"account:{user['id']}"
    updated_at = utcnow().isoformat()
    row = db.get(ResidentState, (owner, key))
    if row is None:
        row = ResidentState(resident_id=owner, state_key=key, value_json=value_json, updated_at=updated_at)
        db.add(row)
    else:
        row.value_json = value_json
        row.updated_at = updated_at
    db.commit()
    return {"module": key, "value": payload.value, "updated_at": updated_at}


def require_society_admin_or_super(user: dict[str, Any] = Depends(require_roles("society_admin", "super_admin"))) -> dict[str, Any]:
    return user


@app.get("/api/societies/{society_id}")
def get_society(society_id: int, user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> dict[str, Any]:
    require_society_access(society_id, user, db)
    society = db.get(Society, society_id)
    if not society:
        raise HTTPException(status_code=404, detail="Society was not found.")
    return {"id": society.id, "name": society.name, "slug": society.slug}


@app.post("/api/super-admin/societies", status_code=status.HTTP_201_CREATED)
def create_society(payload: SocietyInput, user: dict[str, Any] = Depends(require_roles("super_admin")), db: Session = Depends(get_db)) -> dict[str, Any]:
    society = Society(name=payload.name, slug=payload.slug, created_at=utcnow())
    db.add(society)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="A society with that slug already exists.") from exc
    return {"id": society.id, "name": society.name, "slug": society.slug}


@app.post("/api/super-admin/societies/{society_id}/memberships", status_code=status.HTTP_201_CREATED)
def approve_membership(society_id: int, payload: MembershipInput, user: dict[str, Any] = Depends(require_roles("super_admin")), db: Session = Depends(get_db)) -> dict[str, Any]:
    if not db.get(Society, society_id):
        raise HTTPException(status_code=404, detail="Society was not found.")
    target = db.get(User, payload.user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User was not found.")
    _require_role_assignment(db, target.id, payload.role)
    membership = db.scalar(select(SocietyMembership).where(SocietyMembership.user_id == target.id, SocietyMembership.society_id == society_id))
    if membership:
        membership.role_code = payload.role
        membership.status = "active"
    else:
        membership = SocietyMembership(user_id=target.id, society_id=society_id, role_code=payload.role, status="active", created_at=utcnow())
        db.add(membership)
    db.commit()
    return {"user_id": target.id, "society_id": society_id, "role": payload.role, "status": "active"}


# Society registration, residential structures, and resident membership.
def _application_out(application: SocietyRegistrationApplication) -> dict[str, Any]:
    return {
        "id": application.id, "status": application.status, "society_name": application.society_name,
        "slug": application.slug, "registration_number": application.registration_number,
        "contact_name": application.contact_name, "contact_email": application.contact_email,
        "contact_phone": application.contact_phone, "address": application.address,
        "city": application.city, "region": application.region, "country": application.country,
        "postal_code": application.postal_code, "description": application.description,
        "structure": application.structure or [], "society_id": application.society_id,
        "additional_info_request": application.additional_info_request, "rejection_reason": application.rejection_reason,
        "created_at": application.created_at, "updated_at": application.updated_at,
        "submitted_at": application.submitted_at, "reviewed_at": application.reviewed_at,
        "reviews": [{"action": r.action, "note": r.note, "created_at": r.created_at,
                     "reviewer_name": r.reviewer.name if r.reviewer else "Former administrator"}
                    for r in application.reviews],
    }


def _application_token(application_id: int, raw_token: str | None, db: Session) -> SocietyRegistrationApplication:
    application = db.get(SocietyRegistrationApplication, application_id)
    if not application:
        raise HTTPException(status_code=404, detail="Registration application was not found.")
    if not raw_token or not secrets.compare_digest(application.tracking_token_hash, _hash_secret(raw_token)):
        raise HTTPException(status_code=403, detail="A valid application tracking token is required.")
    return application


def _slugify(value: str) -> str:
    result = re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")
    if not result:
        raise HTTPException(status_code=422, detail="A society slug could not be generated from its name.")
    return result[:100].rstrip("-")


def _application_structure_create(db: Session, society: Society, structure: list[dict[str, Any]]) -> None:
    for building_spec in structure:
        building = Building(society_id=society.id, name=building_spec["name"], code=building_spec.get("code"))
        db.add(building)
        db.flush()
        for wing_spec in building_spec.get("wings", []):
            wing = Wing(building_id=building.id, name=wing_spec["name"], code=wing_spec.get("code"))
            db.add(wing)
            db.flush()
            for floor_spec in wing_spec.get("floors", []):
                floor = Floor(wing_id=wing.id, level_number=floor_spec["level_number"], label=floor_spec["label"], flat_capacity=floor_spec["flat_capacity"])
                db.add(floor)
                db.flush()
                for unit_number in floor_spec.get("unit_numbers", []):
                    db.add(Flat(floor_id=floor.id, unit_number=unit_number))


def _flat_scope(flat_id: int, user: dict[str, Any], db: Session, *, active: bool = True) -> tuple[Flat, Society]:
    flat = db.get(Flat, flat_id)
    if not flat:
        raise HTTPException(status_code=404, detail="Flat was not found.")
    society_id = flat.floor.wing.building.society_id
    if user["role"] in {"society_admin", "super_admin"}:
        require_society_access(society_id, user, db)
    else:
        occupied = db.scalar(select(FlatOccupancy.id).where(FlatOccupancy.flat_id == flat_id, FlatOccupancy.user_id == user["id"], FlatOccupancy.status == "active"))
        if not occupied:
            raise HTTPException(status_code=403, detail="Residents can access only flats where they have an active membership.")
    society = db.get(Society, society_id)
    if active and (not flat.is_active or not flat.floor.is_active or not flat.floor.wing.is_active
                   or not flat.floor.wing.building.is_active or not society or society.status != "active"):
        raise HTTPException(status_code=409, detail="This flat or society is inactive.")
    return flat, society


def _active_occupants(db: Session, flat_id: int) -> list[FlatOccupancy]:
    return db.scalars(select(FlatOccupancy).where(FlatOccupancy.flat_id == flat_id, FlatOccupancy.status == "active").order_by(FlatOccupancy.starts_at, FlatOccupancy.id)).all()


def _flat_out(flat: Flat, db: Session) -> dict[str, Any]:
    occupants = _active_occupants(db, flat.id)
    return {"id": flat.id, "floor_id": flat.floor_id, "unit_number": flat.unit_number,
            "max_occupants": flat.max_occupants, "occupant_count": len(occupants),
            "is_occupied": bool(occupants), "is_active": flat.is_active}


def _occupant_out(occupancy: FlatOccupancy) -> dict[str, Any]:
    return {"id": occupancy.id, "user_id": occupancy.user_id, "name": occupancy.user.name,
            "email": occupancy.user.email, "occupancy_role": occupancy.occupancy_role,
            "status": occupancy.status, "starts_at": occupancy.starts_at, "ends_at": occupancy.ends_at}


def _ensure_resident_profile(db: Session, target: User, society_id: int, payload: ResidentCreate | None = None) -> tuple[SocietyMembership, ResidentProfile]:
    _require_role_assignment(db, target.id, "resident")
    membership = db.scalar(select(SocietyMembership).where(
        SocietyMembership.user_id == target.id, SocietyMembership.society_id == society_id,
        SocietyMembership.role_code == "resident"))
    if membership is None:
        membership = SocietyMembership(user_id=target.id, society_id=society_id, role_code="resident", status="active", created_at=utcnow())
        db.add(membership)
        db.flush()
    elif membership.status == "revoked":
        membership.status = "active"
    profile = db.scalar(select(ResidentProfile).where(ResidentProfile.user_id == target.id, ResidentProfile.society_id == society_id))
    if profile is None:
        profile = ResidentProfile(user_id=target.id, society_id=society_id, membership_id=membership.id)
        db.add(profile)
    if payload:
        profile.phone = payload.phone
        profile.emergency_contact_name = payload.emergency_contact_name
        profile.emergency_contact_phone = payload.emergency_contact_phone
    db.flush()
    return membership, profile


def _assign_occupant(flat: Flat, target: User, society_id: int, role: str, authorized_by: int, db: Session) -> FlatOccupancy:
    if not flat.is_active or not flat.floor.is_active or not flat.floor.wing.is_active or not flat.floor.wing.building.is_active:
        raise HTTPException(status_code=409, detail="Residents cannot be assigned to an inactive flat or structure.")
    db.flush()
    db.refresh(flat, with_for_update=True)
    duplicate = db.scalar(select(FlatOccupancy.id).where(FlatOccupancy.flat_id == flat.id, FlatOccupancy.user_id == target.id, FlatOccupancy.status == "active"))
    if duplicate:
        raise HTTPException(status_code=409, detail="This user already has an active membership in the flat.")
    active_count = len(_active_occupants(db, flat.id))
    if active_count >= flat.max_occupants:
        raise HTTPException(status_code=409, detail="Flat occupant capacity has been reached.")
    membership, _ = _ensure_resident_profile(db, target, society_id)
    occupancy = FlatOccupancy(flat_id=flat.id, user_id=target.id, membership_id=membership.id,
                              occupancy_role=role, status="active", starts_at=utcnow(), authorized_by_id=authorized_by)
    db.add(occupancy)
    db.flush()
    return occupancy


@app.post("/api/registration/applications", response_model=SocietyApplicationSubmitOut, status_code=status.HTTP_201_CREATED)
def create_registration_application(payload: SocietyApplicationCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
    token = secrets.token_urlsafe(40)
    now = utcnow()
    application = SocietyRegistrationApplication(
        tracking_token_hash=_hash_secret(token), status="draft" if payload.save_as_draft else "submitted",
        society_name=payload.society_name, slug=payload.slug, registration_number=payload.registration_number,
        contact_name=payload.contact_name, contact_email=payload.contact_email, contact_phone=payload.contact_phone,
        address=payload.address, city=payload.city, region=payload.region, country=payload.country,
        postal_code=payload.postal_code, description=payload.description,
        structure=[item.model_dump() for item in payload.structure], created_at=now, updated_at=now,
        submitted_at=None if payload.save_as_draft else now)
    db.add(application)
    db.commit()
    db.refresh(application)
    return _application_out(application) | {"tracking_token": token}


@app.get("/api/registration/applications", response_model=list[SocietyApplicationOut])
def list_registration_applications(status_filter: str | None = None, limit: int = 100, offset: int = 0,
                                   user: dict[str, Any] = Depends(require_roles("super_admin")), db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    if status_filter and status_filter not in {"draft", "submitted", "under_review", "additional_info_required", "approved", "rejected"}:
        raise HTTPException(status_code=422, detail="Unknown application status.")
    query = select(SocietyRegistrationApplication).order_by(SocietyRegistrationApplication.created_at.desc()).limit(min(max(limit, 1), 200)).offset(max(offset, 0))
    if status_filter:
        query = query.where(SocietyRegistrationApplication.status == status_filter)
    return [_application_out(row) for row in db.scalars(query).all()]


@app.get("/api/registration/applications/{application_id}", response_model=SocietyApplicationOut)
def get_registration_application(application_id: int, x_application_token: str | None = Header(default=None),
                                 user: dict[str, Any] | None = Depends(get_optional_user), db: Session = Depends(get_db)) -> dict[str, Any]:
    application = db.get(SocietyRegistrationApplication, application_id)
    if not application:
        raise HTTPException(status_code=404, detail="Registration application was not found.")
    is_admin = bool(user and user["role"] == "super_admin")
    if not is_admin:
        _application_token(application_id, x_application_token, db)
    return _application_out(application)


@app.patch("/api/registration/applications/{application_id}", response_model=SocietyApplicationOut)
def update_registration_application(application_id: int, payload: SocietyApplicationUpdate,
                                    x_application_token: str | None = Header(default=None), db: Session = Depends(get_db)) -> dict[str, Any]:
    application = _application_token(application_id, x_application_token, db)
    if application.status not in {"draft", "additional_info_required"}:
        raise HTTPException(status_code=409, detail="Only draft or information-requested applications can be edited.")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(application, key, [item.model_dump() for item in value] if key == "structure" and value is not None else value)
    application.updated_at = utcnow()
    db.commit()
    db.refresh(application)
    return _application_out(application)


@app.post("/api/registration/applications/{application_id}/submit", response_model=SocietyApplicationOut)
def submit_registration_application(application_id: int, x_application_token: str | None = Header(default=None),
                                    db: Session = Depends(get_db)) -> dict[str, Any]:
    application = _application_token(application_id, x_application_token, db)
    if application.status not in {"draft", "additional_info_required"}:
        raise HTTPException(status_code=409, detail="This application cannot be submitted in its current status.")
    application.status = "submitted"
    application.submitted_at = utcnow()
    application.updated_at = application.submitted_at
    application.additional_info_request = None
    db.commit()
    db.refresh(application)
    return _application_out(application)


@app.post("/api/registration/applications/{application_id}/review", response_model=SocietyApplicationOut)
def review_registration_application(application_id: int, payload: ApplicationReviewInput,
                                    user: dict[str, Any] = Depends(require_roles("super_admin")), db: Session = Depends(get_db)) -> dict[str, Any]:
    application = db.get(SocietyRegistrationApplication, application_id)
    if not application:
        raise HTTPException(status_code=404, detail="Registration application was not found.")
    if application.status in {"approved", "rejected"}:
        raise HTTPException(status_code=409, detail="This application has already reached a final status.")
    if application.status == "draft":
        raise HTTPException(status_code=409, detail="Applicants must submit a draft before it can be reviewed.")
    if payload.action in {"rejected", "additional_info_required"} and not payload.note:
        raise HTTPException(status_code=422, detail="A reason is required for rejection or additional information.")
    now = utcnow()
    if payload.action == "approved":
        slug = application.slug or _slugify(application.society_name)
        if db.scalar(select(Society.id).where(Society.slug == slug)):
            raise HTTPException(status_code=409, detail="That society slug is already in use; update the application before approval.")
        society = Society(name=application.society_name, slug=slug, status="active", created_at=now)
        db.add(society)
        db.flush()
        try:
            _application_structure_create(db, society, application.structure or [])
            application.society_id = society.id
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(status_code=409, detail="The submitted residential structure conflicts with existing records.") from exc
    application.status = payload.action
    application.reviewed_by_id = user["id"]
    application.reviewed_at = now
    application.updated_at = now
    application.additional_info_request = payload.note if payload.action == "additional_info_required" else None
    application.rejection_reason = payload.note if payload.action == "rejected" else None
    db.add(SocietyRegistrationReview(application_id=application.id, reviewer_id=user["id"], action=payload.action, note=payload.note, created_at=now))
    db.commit()
    db.refresh(application)
    return _application_out(application)


@app.get("/api/societies/{society_id}/buildings", response_model=list[BuildingOut])
def list_buildings(society_id: int, user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    require_society_access(society_id, user, db)
    if not db.get(Society, society_id):
        raise HTTPException(status_code=404, detail="Society was not found.")
    rows = db.scalars(select(Building).where(Building.society_id == society_id).order_by(Building.id)).all()
    return [{"id": x.id, "society_id": x.society_id, "name": x.name, "code": x.code, "is_active": x.is_active} for x in rows]


@app.post("/api/societies/{society_id}/buildings", response_model=BuildingOut, status_code=status.HTTP_201_CREATED)
def create_building(society_id: int, payload: BuildingCreate, user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> dict[str, Any]:
    require_society_access(society_id, user, db)
    if not db.get(Society, society_id):
        raise HTTPException(status_code=404, detail="Society was not found.")
    row = Building(society_id=society_id, name=payload.name, code=payload.code)
    db.add(row)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="A building with that name already exists in this society.") from exc
    db.refresh(row)
    return {"id": row.id, "society_id": row.society_id, "name": row.name, "code": row.code, "is_active": row.is_active}


@app.patch("/api/buildings/{building_id}", response_model=BuildingOut)
def update_building(building_id: int, payload: BuildingUpdate, user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> dict[str, Any]:
    row = db.get(Building, building_id)
    if not row:
        raise HTTPException(status_code=404, detail="Building was not found.")
    require_society_access(row.society_id, user, db)
    data = payload.model_dump(exclude_unset=True)
    if data.get("is_active") is False:
        occupied = db.scalar(select(FlatOccupancy.id).join(Flat).join(Floor).join(Wing).where(
            Wing.building_id == building_id, FlatOccupancy.status == "active", Flat.is_active.is_(True)))
        if occupied:
            raise HTTPException(status_code=409, detail="End active flat memberships before deactivating this building.")
    for key, value in data.items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "society_id": row.society_id, "name": row.name, "code": row.code, "is_active": row.is_active}


@app.get("/api/buildings/{building_id}/wings", response_model=list[WingOut])
def list_wings(building_id: int, user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    building = db.get(Building, building_id)
    if not building:
        raise HTTPException(status_code=404, detail="Building was not found.")
    require_society_access(building.society_id, user, db)
    return [{"id": x.id, "building_id": x.building_id, "name": x.name, "code": x.code, "is_active": x.is_active} for x in db.scalars(select(Wing).where(Wing.building_id == building_id).order_by(Wing.id)).all()]


@app.post("/api/buildings/{building_id}/wings", response_model=WingOut, status_code=status.HTTP_201_CREATED)
def create_wing(building_id: int, payload: WingCreate, user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> dict[str, Any]:
    building = db.get(Building, building_id)
    if not building:
        raise HTTPException(status_code=404, detail="Building was not found.")
    require_society_access(building.society_id, user, db)
    row = Wing(building_id=building_id, name=payload.name, code=payload.code)
    db.add(row)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="A wing with that name already exists in this building.") from exc
    db.refresh(row)
    return {"id": row.id, "building_id": row.building_id, "name": row.name, "code": row.code, "is_active": row.is_active}


@app.patch("/api/wings/{wing_id}", response_model=WingOut)
def update_wing(wing_id: int, payload: WingUpdate, user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> dict[str, Any]:
    row = db.get(Wing, wing_id)
    if not row:
        raise HTTPException(status_code=404, detail="Wing was not found.")
    require_society_access(row.building.society_id, user, db)
    data = payload.model_dump(exclude_unset=True)
    if data.get("is_active") is False:
        occupied = db.scalar(select(FlatOccupancy.id).join(Flat).join(Floor).where(
            Floor.wing_id == wing_id, FlatOccupancy.status == "active", Flat.is_active.is_(True)))
        if occupied:
            raise HTTPException(status_code=409, detail="End active flat memberships before deactivating this wing.")
    for key, value in data.items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "building_id": row.building_id, "name": row.name, "code": row.code, "is_active": row.is_active}


@app.get("/api/wings/{wing_id}/floors", response_model=list[FloorOut])
def list_floors(wing_id: int, user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    wing = db.get(Wing, wing_id)
    if not wing:
        raise HTTPException(status_code=404, detail="Wing was not found.")
    require_society_access(wing.building.society_id, user, db)
    return [{"id": f.id, "wing_id": f.wing_id, "level_number": f.level_number, "label": f.label,
             "flat_capacity": f.flat_capacity, "active_flat_count": db.scalar(select(func.count(Flat.id)).where(Flat.floor_id == f.id, Flat.is_active.is_(True))) or 0,
             "is_active": f.is_active} for f in db.scalars(select(Floor).where(Floor.wing_id == wing_id).order_by(Floor.level_number)).all()]


@app.post("/api/wings/{wing_id}/floors", response_model=FloorOut, status_code=status.HTTP_201_CREATED)
def create_floor(wing_id: int, payload: FloorCreate, user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> dict[str, Any]:
    wing = db.get(Wing, wing_id)
    if not wing:
        raise HTTPException(status_code=404, detail="Wing was not found.")
    require_society_access(wing.building.society_id, user, db)
    row = Floor(wing_id=wing_id, level_number=payload.level_number, label=payload.label, flat_capacity=payload.flat_capacity)
    db.add(row)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="A floor with that level already exists in this wing.") from exc
    db.refresh(row)
    return {"id": row.id, "wing_id": row.wing_id, "level_number": row.level_number, "label": row.label, "flat_capacity": row.flat_capacity, "active_flat_count": 0, "is_active": row.is_active}


@app.patch("/api/floors/{floor_id}", response_model=FloorOut)
def update_floor(floor_id: int, payload: FloorUpdate, user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> dict[str, Any]:
    row = db.get(Floor, floor_id)
    if not row:
        raise HTTPException(status_code=404, detail="Floor was not found.")
    require_society_access(row.wing.building.society_id, user, db)
    data = payload.model_dump(exclude_unset=True)
    active_count = db.scalar(select(func.count(Flat.id)).where(Flat.floor_id == row.id, Flat.is_active.is_(True))) or 0
    if data.get("flat_capacity", row.flat_capacity) < active_count:
        raise HTTPException(status_code=409, detail="Floor capacity cannot be lower than its active flat count.")
    if data.get("is_active") is False and active_count:
        raise HTTPException(status_code=409, detail="Deactivate or move its flats before deactivating this floor.")
    for key, value in data.items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "wing_id": row.wing_id, "level_number": row.level_number, "label": row.label, "flat_capacity": row.flat_capacity, "active_flat_count": active_count, "is_active": row.is_active}


@app.get("/api/floors/{floor_id}/flats", response_model=list[FlatOut])
def list_flats(floor_id: int, user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    floor = db.get(Floor, floor_id)
    if not floor:
        raise HTTPException(status_code=404, detail="Floor was not found.")
    require_society_access(floor.wing.building.society_id, user, db)
    return [_flat_out(flat, db) for flat in db.scalars(select(Flat).where(Flat.floor_id == floor_id).order_by(Flat.unit_number)).all()]


@app.post("/api/floors/{floor_id}/flats", response_model=FlatOut, status_code=status.HTTP_201_CREATED)
def create_flat(floor_id: int, payload: FlatCreate, user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> dict[str, Any]:
    floor = db.get(Floor, floor_id)
    if not floor:
        raise HTTPException(status_code=404, detail="Floor was not found.")
    require_society_access(floor.wing.building.society_id, user, db)
    if not floor.is_active or not floor.wing.is_active or not floor.wing.building.is_active:
        raise HTTPException(status_code=409, detail="Cannot add a flat to an inactive structure.")
    count = db.scalar(select(func.count(Flat.id)).where(Flat.floor_id == floor_id, Flat.is_active.is_(True))) or 0
    if count >= floor.flat_capacity:
        raise HTTPException(status_code=409, detail="Configured floor flat capacity has been reached.")
    row = Flat(floor_id=floor_id, unit_number=payload.unit_number, max_occupants=payload.max_occupants)
    db.add(row)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="That flat unit already exists on this floor.") from exc
    db.refresh(row)
    return _flat_out(row, db)


@app.patch("/api/flats/{flat_id}", response_model=FlatOut)
def update_flat(flat_id: int, payload: FlatUpdate, user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> dict[str, Any]:
    flat = db.get(Flat, flat_id)
    if not flat:
        raise HTTPException(status_code=404, detail="Flat was not found.")
    require_society_access(flat.floor.wing.building.society_id, user, db)
    data = payload.model_dump(exclude_unset=True)
    occupants = _active_occupants(db, flat.id)
    if data.get("max_occupants", flat.max_occupants) < len(occupants):
        raise HTTPException(status_code=409, detail="Maximum occupants cannot be lower than current occupancy.")
    if data.get("is_active") is False and occupants:
        raise HTTPException(status_code=409, detail="End active resident memberships before deactivating this flat.")
    for key, value in data.items():
        setattr(flat, key, value)
    db.commit()
    db.refresh(flat)
    return _flat_out(flat, db)


@app.get("/api/flats/{flat_id}", response_model=FlatOut)
def get_flat(flat_id: int, user: dict[str, Any] = Depends(get_current_user), db: Session = Depends(get_db)) -> dict[str, Any]:
    flat, _ = _flat_scope(flat_id, user, db)
    return _flat_out(flat, db)


@app.get("/api/flats/{flat_id}/occupants", response_model=list[OccupantOut])
def list_flat_occupants(flat_id: int, user: dict[str, Any] = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    _flat_scope(flat_id, user, db)
    return [_occupant_out(x) for x in _active_occupants(db, flat_id)]


@app.post("/api/flats/{flat_id}/occupants", response_model=OccupantOut, status_code=status.HTTP_201_CREATED)
def add_flat_occupant(flat_id: int, payload: OccupantCreate, user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> dict[str, Any]:
    flat, society = _flat_scope(flat_id, user, db)
    target = db.get(User, payload.user_id)
    if not target or target.disabled_at:
        raise HTTPException(status_code=404, detail="Active user account was not found.")
    occupancy = _assign_occupant(flat, target, society.id, payload.occupancy_role, user["id"], db)
    db.commit()
    db.refresh(occupancy)
    return _occupant_out(occupancy)


@app.delete("/api/flats/{flat_id}/occupants/{occupancy_id}", status_code=status.HTTP_204_NO_CONTENT)
def end_flat_occupant(flat_id: int, occupancy_id: int, user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> None:
    flat, _ = _flat_scope(flat_id, user, db)
    occupancy = db.get(FlatOccupancy, occupancy_id)
    if not occupancy or occupancy.flat_id != flat.id or occupancy.status != "active":
        raise HTTPException(status_code=404, detail="Active flat membership was not found.")
    occupancy.status = "ended"
    occupancy.ends_at = utcnow()
    db.commit()


@app.get("/api/societies/{society_id}/occupancy", response_model=OccupancySummaryOut)
def society_occupancy(society_id: int, user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> dict[str, int]:
    require_society_access(society_id, user, db)
    floors = db.scalars(select(Floor).join(Wing).join(Building).where(Building.society_id == society_id, Building.is_active.is_(True), Wing.is_active.is_(True), Floor.is_active.is_(True))).all()
    flat_ids = db.scalars(select(Flat.id).join(Floor).join(Wing).join(Building).where(Building.society_id == society_id, Building.is_active.is_(True), Wing.is_active.is_(True), Floor.is_active.is_(True), Flat.is_active.is_(True))).all()
    occupied = db.scalars(select(FlatOccupancy.flat_id).where(FlatOccupancy.flat_id.in_(flat_ids), FlatOccupancy.status == "active").distinct()).all() if flat_ids else []
    total = len(flat_ids)
    return {"society_id": society_id, "configured_flat_capacity": sum(f.flat_capacity for f in floors), "total_flats": total, "occupied_flats": len(occupied), "vacant_flats": total - len(occupied)}


@app.get("/api/societies/{society_id}/residents", response_model=list[ResidentOut])
def list_residents(society_id: int, user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    require_society_access(society_id, user, db)
    rows = db.scalars(select(ResidentProfile).join(SocietyMembership).join(User).where(ResidentProfile.society_id == society_id).order_by(User.name)).all()
    return [{"id": p.id, "user_id": p.user_id, "society_id": p.society_id, "name": p.user.name, "email": p.user.email, "phone": p.phone,
             "emergency_contact_name": p.emergency_contact_name, "emergency_contact_phone": p.emergency_contact_phone,
             "membership_id": p.membership_id, "membership_status": p.membership.status} for p in rows]


@app.get("/api/societies/{society_id}/visitor-flats")
def visitor_flats(society_id: int, user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    require_society_access(society_id, user, db)
    rows = db.scalars(select(Flat).join(Floor).join(Wing).join(Building)
        .where(Building.society_id == society_id, Flat.is_active == True).order_by(Building.name, Wing.name, Flat.unit_number)).all()
    result = []
    for flat in rows:
        label = _flat_label(flat)
        occupants = db.scalars(select(FlatOccupancy).where(FlatOccupancy.flat_id == flat.id,
            FlatOccupancy.status == "active").order_by(FlatOccupancy.id)).all()
        for occupant in occupants:
            profile = db.scalar(select(ResidentProfile).where(ResidentProfile.user_id == occupant.user_id,
                ResidentProfile.society_id == society_id, ResidentProfile.membership.has(status="active")))
            if profile:
                result.append({"flat_id": flat.id, "flat_label": label, "resident_profile_id": profile.id,
                    "resident_name": profile.user.name, "resident_email": profile.user.email})
    return result


@app.post("/api/societies/{society_id}/residents", response_model=ResidentOut, status_code=status.HTTP_201_CREATED)
def add_resident(society_id: int, payload: ResidentCreate, user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> dict[str, Any]:
    require_society_access(society_id, user, db)
    target = db.get(User, payload.user_id)
    if not target or target.disabled_at:
        raise HTTPException(status_code=404, detail="Active user account was not found.")
    membership, profile = _ensure_resident_profile(db, target, society_id, payload)
    db.commit()
    db.refresh(profile)
    return {"id": profile.id, "user_id": profile.user_id, "society_id": profile.society_id, "name": target.name, "email": target.email,
            "phone": profile.phone, "emergency_contact_name": profile.emergency_contact_name, "emergency_contact_phone": profile.emergency_contact_phone,
            "membership_id": membership.id, "membership_status": membership.status}


@app.get("/api/residents/me", response_model=list[ResidentOut])
def my_resident_profiles(user: dict[str, Any] = Depends(require_resident), db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    profiles = db.scalars(select(ResidentProfile).where(ResidentProfile.user_id == user["id"]).order_by(ResidentProfile.id)).all()
    return [{"id": p.id, "user_id": p.user_id, "society_id": p.society_id, "name": user["name"], "email": user["email"], "phone": p.phone,
             "emergency_contact_name": p.emergency_contact_name, "emergency_contact_phone": p.emergency_contact_phone,
             "membership_id": p.membership_id, "membership_status": p.membership.status} for p in profiles]


@app.get("/api/residents/me/flats", response_model=list[dict[str, Any]])
def my_flats(user: dict[str, Any] = Depends(require_resident), db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    occupancies = db.scalars(select(FlatOccupancy).where(FlatOccupancy.user_id == user["id"], FlatOccupancy.status == "active").order_by(FlatOccupancy.starts_at)).all()
    result = []
    for item in occupancies:
        flat, society = _flat_scope(item.flat_id, user, db)
        result.append({"flat": _flat_out(flat, db), "society": {"id": society.id, "name": society.name, "slug": society.slug}, "occupancy": _occupant_out(item)})
    return result


@app.get("/api/residents/{profile_id}", response_model=ResidentOut)
def get_resident(profile_id: int, user: dict[str, Any] = Depends(get_current_user), db: Session = Depends(get_db)) -> dict[str, Any]:
    profile = db.get(ResidentProfile, profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Resident profile was not found.")
    if user["role"] in {"society_admin", "super_admin"}:
        require_society_access(profile.society_id, user, db)
    elif profile.user_id != user["id"]:
        raise HTTPException(status_code=403, detail="Residents can access only their own profile.")
    return {"id": profile.id, "user_id": profile.user_id, "society_id": profile.society_id, "name": profile.user.name, "email": profile.user.email,
            "phone": profile.phone, "emergency_contact_name": profile.emergency_contact_name, "emergency_contact_phone": profile.emergency_contact_phone,
            "membership_id": profile.membership_id, "membership_status": profile.membership.status}


@app.patch("/api/residents/{profile_id}", response_model=ResidentOut)
def update_resident(profile_id: int, payload: ResidentProfileUpdate, user: dict[str, Any] = Depends(get_current_user), db: Session = Depends(get_db)) -> dict[str, Any]:
    profile = db.get(ResidentProfile, profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Resident profile was not found.")
    if user["role"] in {"society_admin", "super_admin"}:
        require_society_access(profile.society_id, user, db)
    elif profile.user_id != user["id"]:
        raise HTTPException(status_code=403, detail="Residents can update only their own profile.")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, key, value)
    db.commit()
    db.refresh(profile)
    return {"id": profile.id, "user_id": profile.user_id, "society_id": profile.society_id, "name": profile.user.name, "email": profile.user.email,
            "phone": profile.phone, "emergency_contact_name": profile.emergency_contact_name, "emergency_contact_phone": profile.emergency_contact_phone,
            "membership_id": profile.membership_id, "membership_status": profile.membership.status}


@app.patch("/api/societies/{society_id}/memberships/{membership_id}", response_model=ResidentOut)
def update_membership(society_id: int, membership_id: int, payload: MembershipUpdate,
                      user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> dict[str, Any]:
    require_society_access(society_id, user, db)
    membership = db.get(SocietyMembership, membership_id)
    if not membership or membership.society_id != society_id or membership.role_code != "resident":
        raise HTTPException(status_code=404, detail="Resident membership was not found in this society.")
    membership.status = payload.status
    if payload.status != "active":
        for occupancy in db.scalars(select(FlatOccupancy).where(FlatOccupancy.membership_id == membership.id, FlatOccupancy.status == "active")).all():
            occupancy.status = "ended"
            occupancy.ends_at = utcnow()
    db.commit()
    profile = membership.profile
    return {"id": profile.id, "user_id": profile.user_id, "society_id": profile.society_id, "name": profile.user.name, "email": profile.user.email,
            "phone": profile.phone, "emergency_contact_name": profile.emergency_contact_name, "emergency_contact_phone": profile.emergency_contact_phone,
            "membership_id": membership.id, "membership_status": membership.status}


@app.post("/api/flats/{flat_id}/invitations", response_model=InvitationOut, status_code=status.HTTP_201_CREATED)
def invite_resident(flat_id: int, payload: InvitationCreate, user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> dict[str, Any]:
    flat, society = _flat_scope(flat_id, user, db)
    token = secrets.token_urlsafe(40)
    now = utcnow()
    invitation = ResidentInvitation(society_id=society.id, flat_id=flat.id, email=payload.email,
        occupancy_role=payload.occupancy_role, token_hash=_hash_secret(token), status="pending",
        invited_by_id=user["id"], created_at=now, expires_at=now + timedelta(days=7))
    db.add(invitation)
    db.commit()
    db.refresh(invitation)
    return {"id": invitation.id, "flat_id": invitation.flat_id, "email": invitation.email,
            "occupancy_role": invitation.occupancy_role, "status": invitation.status,
            "expires_at": invitation.expires_at, "invitation_token": token}


@app.get("/api/flats/{flat_id}/invitations", response_model=list[InvitationOut])
def list_resident_invitations(flat_id: int, user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    _flat_scope(flat_id, user, db)
    invitations = db.scalars(select(ResidentInvitation).where(ResidentInvitation.flat_id == flat_id).order_by(ResidentInvitation.created_at.desc())).all()
    return [{"id": row.id, "flat_id": row.flat_id, "email": row.email, "occupancy_role": row.occupancy_role,
             "status": row.status, "expires_at": row.expires_at, "invitation_token": None} for row in invitations]


@app.post("/api/residents/invitations/accept", response_model=InviteAcceptOut)
def accept_resident_invitation(payload: InvitationAccept, user: dict[str, Any] = Depends(require_resident), db: Session = Depends(get_db)) -> dict[str, Any]:
    invitation = db.scalar(select(ResidentInvitation).where(ResidentInvitation.token_hash == _hash_secret(payload.token)))
    if not invitation or invitation.status != "pending" or _is_expired(invitation.expires_at):
        raise HTTPException(status_code=400, detail="Invitation token is invalid, expired, or already used.")
    target = db.get(User, user["id"])
    if not target or target.email.lower() != invitation.email.lower():
        raise HTTPException(status_code=403, detail="Sign in with the account matching the invitation email.")
    # The invited account is expected not to have flat access before acceptance.
    flat = db.get(Flat, invitation.flat_id)
    society = db.get(Society, invitation.society_id)
    if not flat or not society or flat.floor.wing.building.society_id != society.id or society.status != "active":
        raise HTTPException(status_code=409, detail="The invited flat or society is no longer active.")
    occupancy = _assign_occupant(flat, target, society.id, invitation.occupancy_role, invitation.invited_by_id, db)
    invitation.status = "accepted"
    invitation.accepted_user_id = target.id
    invitation.accepted_at = utcnow()
    db.commit()
    return {"invitation_id": invitation.id, "flat_id": flat.id, "society_id": society.id,
            "resident_profile_id": occupancy.membership.profile.id, "occupancy_id": occupancy.id,
            "occupancy_role": occupancy.occupancy_role, "status": invitation.status}


@app.delete("/api/residents/invitations/{invitation_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_resident_invitation(invitation_id: int, user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> None:
    invitation = db.get(ResidentInvitation, invitation_id)
    if not invitation:
        raise HTTPException(status_code=404, detail="Invitation was not found.")
    require_society_access(invitation.society_id, user, db)
    if invitation.status == "pending":
        invitation.status = "revoked"
        db.commit()


# Complaint lifecycle. A single server-side state transition helper records every change.
COMPLAINT_TRANSITIONS: dict[str, set[str]] = {
    "submitted": {"under_review", "assigned", "in_progress", "resolved"},
    "under_review": {"assigned", "in_progress", "resolved"},
    "assigned": {"under_review", "in_progress", "resolved"},
    "in_progress": {"assigned", "resolved"},
    "resolved": {"closed", "reopened"},
    "closed": {"reopened"},
    "reopened": {"under_review", "assigned", "in_progress", "resolved"},
}
COMPLAINT_UPLOAD_LIMIT = 5 * 1024 * 1024
COMPLAINT_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}


def _looks_like_image(content_type: str, content: bytes) -> bool:
    signatures = {
        "image/jpeg": content.startswith(b"\xff\xd8\xff"),
        "image/png": content.startswith(b"\x89PNG\r\n\x1a\n"),
        "image/webp": len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP",
        "image/gif": content.startswith((b"GIF87a", b"GIF89a")),
    }
    return signatures.get(content_type, False)


def _complaint_scope(complaint_id: int, user: dict[str, Any], db: Session) -> Complaint:
    complaint = db.get(Complaint, complaint_id)
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint was not found.")
    if user["role"] in {"society_admin", "super_admin"}:
        require_society_access(complaint.society_id, user, db)
    elif user["role"] == "resident":
        if complaint.resident.user_id != user["id"]:
            raise HTTPException(status_code=403, detail="Residents can access only their own complaints.")
    else:
        raise HTTPException(status_code=403, detail="Your role cannot access complaints.")
    return complaint


def _complaint_update(db: Session, complaint: Complaint, author_id: int, kind: str, body: str,
                      from_status: str | None = None, to_status: str | None = None) -> ComplaintUpdate:
    update = ComplaintUpdate(complaint_id=complaint.id, author_id=author_id, kind=kind, body=body,
                             from_status=from_status, to_status=to_status, created_at=utcnow())
    db.add(update)
    complaint.updated_at = utcnow()
    return update


def _change_complaint_status(db: Session, complaint: Complaint, target: str, author_id: int, note: str | None = None) -> None:
    if target not in COMPLAINT_TRANSITIONS.get(complaint.status, set()):
        raise HTTPException(status_code=409, detail=f"Complaint cannot move from {complaint.status} to {target}.")
    previous = complaint.status
    complaint.status = target
    _complaint_update(db, complaint, author_id, "status", note or f"Status changed to {target.replace('_', ' ')}.", previous, target)


def _complaint_out(complaint: Complaint) -> dict[str, Any]:
    floor = complaint.flat.floor
    wing = floor.wing
    building = wing.building
    return {
        "id": complaint.id, "complaint_number": complaint.complaint_number, "society_id": complaint.society_id,
        "flat_id": complaint.flat_id, "flat_label": f"{building.name} · {wing.name} · {complaint.flat.unit_number}",
        "resident_profile_id": complaint.resident_profile_id, "resident_name": complaint.resident.user.name,
        "category_id": complaint.category_id, "category": complaint.category.name, "title": complaint.title,
        "description": complaint.description, "priority": complaint.priority, "status": complaint.status,
        "assigned_staff_id": complaint.assigned_staff_id,
        "assigned_staff_name": complaint.assigned_staff_name or (complaint.assigned_staff.name if complaint.assigned_staff else None),
        "created_at": complaint.created_at, "updated_at": complaint.updated_at,
        "updates": [{"id": row.id, "kind": row.kind, "body": row.body, "from_status": row.from_status,
                     "to_status": row.to_status, "created_at": row.created_at, "author_name": row.author.name}
                    for row in complaint.updates],
        "attachments": [{"id": row.id, "filename": row.filename, "content_type": row.content_type,
                         "byte_size": row.byte_size, "created_at": row.created_at} for row in complaint.attachments],
        "resolutions": [{"id": row.id, "summary": row.summary, "status": row.status,
                         "created_at": row.created_at, "accepted_at": row.accepted_at,
                         "feedback_rating": row.feedback.rating if row.feedback else None} for row in complaint.resolutions],
    }


@app.get("/api/complaints/categories", response_model=list[ComplaintCategoryOut])
def complaint_categories(user: dict[str, Any] = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.scalars(select(ComplaintCategory).where(ComplaintCategory.is_active.is_(True)).order_by(ComplaintCategory.id)).all()
    return [{"id": row.id, "name": row.name, "slug": row.slug} for row in rows]


@app.post("/api/complaints", response_model=ComplaintOut, status_code=status.HTTP_201_CREATED)
def create_complaint(payload: ComplaintCreate, user: dict[str, Any] = Depends(require_resident), db: Session = Depends(get_db)) -> dict[str, Any]:
    flat = db.get(Flat, payload.flat_id)
    if not flat or not flat.is_active:
        raise HTTPException(status_code=404, detail="Active flat was not found.")
    society_id = flat.floor.wing.building.society_id
    society = db.get(Society, society_id)
    if not society or society.status != "active":
        raise HTTPException(status_code=409, detail="Complaints cannot be filed for an inactive society.")
    occupancy = db.scalar(select(FlatOccupancy.id).where(FlatOccupancy.flat_id == flat.id,
                                FlatOccupancy.user_id == user["id"], FlatOccupancy.status == "active"))
    if not occupancy:
        raise HTTPException(status_code=403, detail="You must have an active membership in this flat to submit a complaint.")
    profile = db.scalar(select(ResidentProfile).where(ResidentProfile.user_id == user["id"], ResidentProfile.society_id == society_id))
    if not profile or profile.membership.status != "active":
        raise HTTPException(status_code=403, detail="An active resident profile is required to submit a complaint.")
    category = db.get(ComplaintCategory, payload.category_id)
    if not category or not category.is_active:
        raise HTTPException(status_code=422, detail="Select an active complaint category.")
    now = utcnow()
    complaint = Complaint(complaint_number=f"AE-{uuid.uuid4().hex[:10].upper()}", society_id=society_id,
        flat_id=flat.id, resident_profile_id=profile.id, category_id=category.id, title=payload.title,
        description=payload.description, priority="normal", status="submitted", created_at=now, updated_at=now)
    db.add(complaint)
    db.flush()
    _complaint_update(db, complaint, user["id"], "status", "Complaint submitted to the society team.", None, "submitted")
    db.commit()
    db.refresh(complaint)
    return _complaint_out(complaint)


@app.get("/api/complaints", response_model=list[ComplaintOut])
def list_complaints(status_filter: str | None = None, priority: str | None = None, category_id: int | None = None,
                    search: str | None = None, limit: int = 100, offset: int = 0,
                    user: dict[str, Any] = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    if status_filter and status_filter not in COMPLAINT_TRANSITIONS:
        raise HTTPException(status_code=422, detail="Unknown complaint status.")
    if priority and priority not in {"low", "normal", "high", "urgent"}:
        raise HTTPException(status_code=422, detail="Unknown complaint priority.")
    query = select(Complaint).order_by(Complaint.updated_at.desc(), Complaint.id.desc())
    if user["role"] == "resident":
        query = query.join(ResidentProfile).where(ResidentProfile.user_id == user["id"])
    elif user["role"] == "society_admin":
        query = query.where(Complaint.society_id == user["society_id"])
    elif user["role"] != "super_admin":
        raise HTTPException(status_code=403, detail="Your role cannot access complaints.")
    if status_filter:
        query = query.where(Complaint.status == status_filter)
    if priority:
        query = query.where(Complaint.priority == priority)
    if category_id:
        query = query.where(Complaint.category_id == category_id)
    if search:
        term = f"%{search.strip()}%"
        query = query.join(Complaint.resident).join(ResidentProfile.user).where(or_(
            Complaint.complaint_number.ilike(term), Complaint.title.ilike(term), Complaint.description.ilike(term),
            User.name.ilike(term), Complaint.assigned_staff_name.ilike(term)))
    rows = db.scalars(query.limit(min(max(limit, 1), 200)).offset(max(offset, 0))).unique().all()
    if user["role"] == "super_admin":
        return [_complaint_out(row) for row in rows]
    return [_complaint_out(row) for row in rows]


@app.get("/api/complaints/stats", response_model=ComplaintStatsOut)
def complaint_stats(user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> dict[str, int]:
    query = select(Complaint)
    if user["role"] == "society_admin":
        query = query.where(Complaint.society_id == user["society_id"])
    rows = db.scalars(query).all()
    counts = {key: sum(row.status == key for row in rows) for key in COMPLAINT_TRANSITIONS}
    counts["urgent_open"] = sum(row.priority == "urgent" and row.status not in {"resolved", "closed"} for row in rows)
    return {"total": len(rows), **counts}


@app.get("/api/complaints/{complaint_id}", response_model=ComplaintOut)
def get_complaint(complaint_id: int, user: dict[str, Any] = Depends(get_current_user), db: Session = Depends(get_db)) -> dict[str, Any]:
    return _complaint_out(_complaint_scope(complaint_id, user, db))


@app.post("/api/complaints/{complaint_id}/comments", response_model=ComplaintUpdateOut, status_code=status.HTTP_201_CREATED)
def add_complaint_comment(complaint_id: int, payload: ComplaintCommentInput,
                          user: dict[str, Any] = Depends(get_current_user), db: Session = Depends(get_db)) -> dict[str, Any]:
    complaint = _complaint_scope(complaint_id, user, db)
    if complaint.status == "closed":
        raise HTTPException(status_code=409, detail="Closed complaints cannot receive comments.")
    update = _complaint_update(db, complaint, user["id"], "comment", payload.body.strip())
    db.commit()
    db.refresh(update)
    return {"id": update.id, "kind": update.kind, "body": update.body, "from_status": None,
            "to_status": None, "created_at": update.created_at, "author_name": user["name"]}


@app.post("/api/complaints/{complaint_id}/attachments", response_model=ComplaintAttachmentOut, status_code=status.HTTP_201_CREATED)
async def upload_complaint_attachment(complaint_id: int, file: UploadFile = File(...),
                                      user: dict[str, Any] = Depends(get_current_user), db: Session = Depends(get_db)) -> dict[str, Any]:
    complaint = _complaint_scope(complaint_id, user, db)
    if file.content_type not in COMPLAINT_IMAGE_TYPES:
        raise HTTPException(status_code=415, detail="Only JPEG, PNG, WebP, and GIF complaint images are accepted.")
    content = await file.read(COMPLAINT_UPLOAD_LIMIT + 1)
    if not content or len(content) > COMPLAINT_UPLOAD_LIMIT:
        raise HTTPException(status_code=413, detail="Complaint images must be between 1 byte and 5 MB.")
    if not _looks_like_image(file.content_type, content):
        raise HTTPException(status_code=415, detail="The uploaded file does not match its declared image type.")
    filename = re.sub(r"[^A-Za-z0-9._-]", "_", (file.filename or "complaint-image")[:180])
    row = ComplaintAttachment(complaint_id=complaint.id, uploaded_by_id=user["id"], filename=filename,
        content_type=file.content_type, byte_size=len(content), content=content, created_at=utcnow())
    db.add(row)
    complaint.updated_at = utcnow()
    db.commit()
    db.refresh(row)
    return {"id": row.id, "filename": row.filename, "content_type": row.content_type, "byte_size": row.byte_size, "created_at": row.created_at}


@app.get("/api/complaints/attachments/{attachment_id}/content")
def get_complaint_attachment(attachment_id: int, user: dict[str, Any] = Depends(get_current_user), db: Session = Depends(get_db)) -> Response:
    attachment = db.get(ComplaintAttachment, attachment_id)
    if not attachment:
        raise HTTPException(status_code=404, detail="Complaint attachment was not found.")
    _complaint_scope(attachment.complaint_id, user, db)
    return Response(content=attachment.content, media_type=attachment.content_type,
                    headers={"Content-Disposition": f'inline; filename="{attachment.filename}"', "X-Content-Type-Options": "nosniff"})


@app.post("/api/complaints/{complaint_id}/assign", response_model=ComplaintOut)
def assign_complaint(complaint_id: int, payload: ComplaintAssignmentInput,
                     user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> dict[str, Any]:
    complaint = _complaint_scope(complaint_id, user, db)
    if complaint.status in {"resolved", "closed"}:
        raise HTTPException(status_code=409, detail="Resolved or closed complaints cannot be assigned.")
    target = None
    if payload.assigned_staff_id is not None:
        target = db.get(User, payload.assigned_staff_id)
        if not target or target.disabled_at:
            raise HTTPException(status_code=404, detail="Active staff account was not found.")
        is_admin = _verify_membership(db, target.id, complaint.society_id, "society_admin")
        is_resident = _verify_membership(db, target.id, complaint.society_id, "resident")
        if not (is_admin or is_resident):
            raise HTTPException(status_code=403, detail="Assigned users must have an active membership in this society.")
    staff_name = target.name if target else payload.assigned_staff_name.strip()
    now = utcnow()
    active_assignment = db.scalar(select(ComplaintAssignment).where(ComplaintAssignment.complaint_id == complaint.id,
                                        ComplaintAssignment.ended_at.is_(None)).order_by(ComplaintAssignment.assigned_at.desc()))
    if active_assignment:
        active_assignment.ended_at = now
    assignment = ComplaintAssignment(complaint_id=complaint.id, assigned_by_id=user["id"],
        assigned_staff_id=target.id if target else None, assigned_staff_name=staff_name, note=payload.note, assigned_at=now)
    db.add(assignment)
    complaint.assigned_staff_id = target.id if target else None
    complaint.assigned_staff_name = staff_name
    if complaint.status in {"submitted", "under_review", "reopened"}:
        _change_complaint_status(db, complaint, "assigned", user["id"], payload.note or f"Assigned to {staff_name}.")
    else:
        complaint.updated_at = now
        _complaint_update(db, complaint, user["id"], "progress", payload.note or f"Complaint assigned to {staff_name}.")
    db.commit()
    db.refresh(complaint)
    return _complaint_out(complaint)


@app.patch("/api/complaints/{complaint_id}/priority", response_model=ComplaintOut)
def set_complaint_priority(complaint_id: int, payload: ComplaintPriorityInput,
                           user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> dict[str, Any]:
    complaint = _complaint_scope(complaint_id, user, db)
    old = complaint.priority
    complaint.priority = payload.priority
    _complaint_update(db, complaint, user["id"], "progress", f"Priority changed from {old} to {payload.priority}.")
    db.commit()
    db.refresh(complaint)
    return _complaint_out(complaint)


@app.patch("/api/complaints/{complaint_id}/status", response_model=ComplaintOut)
def set_complaint_status(complaint_id: int, payload: ComplaintStatusInput,
                         user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> dict[str, Any]:
    complaint = _complaint_scope(complaint_id, user, db)
    if payload.status == "resolved":
        raise HTTPException(status_code=422, detail="Use the resolution endpoint to resolve a complaint.")
    if payload.status in {"closed", "reopened"}:
        raise HTTPException(status_code=409, detail="Residents close accepted resolutions or reopen them with a reason.")
    _change_complaint_status(db, complaint, payload.status, user["id"], payload.note)
    db.commit()
    db.refresh(complaint)
    return _complaint_out(complaint)


@app.post("/api/complaints/{complaint_id}/updates", response_model=ComplaintUpdateOut, status_code=status.HTTP_201_CREATED)
def add_complaint_progress(complaint_id: int, payload: ComplaintCommentInput,
                           user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> dict[str, Any]:
    complaint = _complaint_scope(complaint_id, user, db)
    if complaint.status == "closed":
        raise HTTPException(status_code=409, detail="Closed complaints cannot be updated.")
    update = _complaint_update(db, complaint, user["id"], "progress", payload.body.strip())
    db.commit()
    db.refresh(update)
    return {"id": update.id, "kind": update.kind, "body": update.body, "from_status": None,
            "to_status": None, "created_at": update.created_at, "author_name": user["name"]}


@app.post("/api/complaints/{complaint_id}/resolve", response_model=ComplaintOut)
def resolve_complaint(complaint_id: int, payload: ComplaintResolveInput,
                      user: dict[str, Any] = Depends(require_society_admin_or_super), db: Session = Depends(get_db)) -> dict[str, Any]:
    complaint = _complaint_scope(complaint_id, user, db)
    resolution = ComplaintResolution(complaint_id=complaint.id, resolved_by_id=user["id"], summary=payload.summary.strip(),
                                     status="pending", created_at=utcnow())
    db.add(resolution)
    _change_complaint_status(db, complaint, "resolved", user["id"], payload.summary.strip())
    _complaint_update(db, complaint, user["id"], "resolution", payload.summary.strip())
    db.commit()
    db.refresh(complaint)
    return _complaint_out(complaint)


@app.post("/api/complaints/{complaint_id}/resolution/accept", response_model=ComplaintOut)
def accept_complaint_resolution(complaint_id: int, user: dict[str, Any] = Depends(require_resident),
                                db: Session = Depends(get_db)) -> dict[str, Any]:
    complaint = _complaint_scope(complaint_id, user, db)
    if complaint.status != "resolved":
        raise HTTPException(status_code=409, detail="Only a resolved complaint can be accepted.")
    resolution = db.scalar(select(ComplaintResolution).where(ComplaintResolution.complaint_id == complaint.id,
                                ComplaintResolution.status.in_(["pending", "accepted"])).order_by(ComplaintResolution.created_at.desc()))
    if not resolution:
        raise HTTPException(status_code=409, detail="There is no pending resolution to accept.")
    resolution.status = "accepted"
    resolution.accepted_at = utcnow()
    _change_complaint_status(db, complaint, "closed", user["id"], "Resident accepted the resolution and closed the complaint.")
    db.commit()
    db.refresh(complaint)
    return _complaint_out(complaint)


@app.post("/api/complaints/{complaint_id}/reopen", response_model=ComplaintOut)
def reopen_complaint(complaint_id: int, payload: ComplaintReopenInput,
                     user: dict[str, Any] = Depends(require_resident), db: Session = Depends(get_db)) -> dict[str, Any]:
    complaint = _complaint_scope(complaint_id, user, db)
    _change_complaint_status(db, complaint, "reopened", user["id"], payload.reason.strip())
    resolution = db.scalar(select(ComplaintResolution).where(ComplaintResolution.complaint_id == complaint.id,
                                ComplaintResolution.status == "pending").order_by(ComplaintResolution.created_at.desc()))
    if resolution:
        resolution.status = "reopened"
    db.commit()
    db.refresh(complaint)
    return _complaint_out(complaint)


@app.post("/api/complaints/{complaint_id}/feedback", status_code=status.HTTP_201_CREATED)
def complaint_feedback(complaint_id: int, payload: ComplaintFeedbackInput,
                       user: dict[str, Any] = Depends(require_resident), db: Session = Depends(get_db)) -> dict[str, Any]:
    complaint = _complaint_scope(complaint_id, user, db)
    if complaint.status != "closed":
        raise HTTPException(status_code=409, detail="Accept the resolution before leaving feedback.")
    resolution = db.scalar(select(ComplaintResolution).where(ComplaintResolution.complaint_id == complaint.id,
                                ComplaintResolution.status == "accepted").order_by(ComplaintResolution.created_at.desc()))
    if not resolution:
        raise HTTPException(status_code=409, detail="An accepted resolution is required for feedback.")
    if db.scalar(select(ComplaintFeedback.id).where(ComplaintFeedback.resolution_id == resolution.id)):
        raise HTTPException(status_code=409, detail="Feedback has already been submitted for this resolution.")
    feedback = ComplaintFeedback(resolution_id=resolution.id, resident_profile_id=complaint.resident_profile_id,
        rating=payload.rating, comment=payload.comment, created_at=utcnow())
    db.add(feedback)
    if payload.comment:
        _complaint_update(db, complaint, user["id"], "feedback", payload.comment.strip())
    db.commit()
    db.refresh(feedback)
    return {"id": feedback.id, "resolution_id": feedback.resolution_id, "rating": feedback.rating,
            "comment": feedback.comment, "created_at": feedback.created_at}


# Visitor passes, resident-approved walk-ins, recurring credentials and verified entry/exit history.
def _visitor_profile_for_flat(flat_id: int, user: dict[str, Any], db: Session) -> tuple[Flat, Society, ResidentProfile]:
    flat = db.get(Flat, flat_id)
    if not flat or not flat.is_active:
        raise HTTPException(status_code=404, detail="Active flat was not found.")
    society_id = flat.floor.wing.building.society_id
    society = db.get(Society, society_id)
    if not society or society.status != "active":
        raise HTTPException(status_code=409, detail="Visitor access is unavailable for an inactive society.")
    if user["role"] == "resident":
        occupancy = db.scalar(select(FlatOccupancy.id).where(FlatOccupancy.flat_id == flat_id,
                                    FlatOccupancy.user_id == user["id"], FlatOccupancy.status == "active"))
        profile = db.scalar(select(ResidentProfile).where(ResidentProfile.user_id == user["id"],
                                      ResidentProfile.society_id == society_id))
        if not occupancy or not profile or profile.membership.status != "active":
            raise HTTPException(status_code=403, detail="An active flat membership is required for visitor access.")
        return flat, society, profile
    require_society_access(society_id, user, db)
    raise HTTPException(status_code=403, detail="Only residents may create visitor passes or recurring authorizations.")


def _visitor_status(row: VisitorPass | VisitorAuthorization | VisitorRequest) -> str:
    now = datetime.now(timezone.utc)
    if isinstance(row, VisitorPass):
        if row.status == "approved" and _as_utc(row.expires_at) <= now:
            return "expired"
        return row.status
    if isinstance(row, VisitorAuthorization):
        if row.status == "active" and (_as_utc(row.valid_until) <= now or _as_utc(row.valid_from) > now):
            return "expired" if _as_utc(row.valid_until) <= now else "scheduled"
        return row.status
    if row.status == "pending" and _as_utc(row.expires_at) <= now:
        return "expired"
    return row.status


def _flat_label(flat: Flat) -> str:
    return f"{flat.floor.wing.building.name} · {flat.floor.wing.name} · {flat.unit_number}"


def _visitor_qr_svg(payload: str) -> str | None:
    try:
        import qrcode
        import qrcode.image.svg
    except ImportError:
        return None
    image = qrcode.make(payload, image_factory=qrcode.image.svg.SvgPathImage, box_size=6, border=3)
    rendered = image.to_string()
    return rendered.decode("utf-8") if isinstance(rendered, bytes) else str(rendered)


def _pass_out(row: VisitorPass, qr_payload: str | None = None) -> dict[str, Any]:
    entry = next((event for event in row.events if event.event_type == "entry"), None)
    exit_event = next((event for event in row.events if event.event_type == "exit"), None)
    return {"id": row.id, "pass_code": row.pass_code, "society_id": row.society_id, "flat_id": row.flat_id,
        "flat_label": _flat_label(row.flat), "resident_name": row.resident.user.name,
        "visitor_name": row.visitor_name, "visitor_phone": row.visitor_phone,
        "relationship_label": row.relationship_label, "purpose": row.purpose,
        "starts_at": row.starts_at, "expires_at": row.expires_at, "status": _visitor_status(row),
        "created_at": row.created_at, "entry_at": entry.occurred_at if entry else None,
        "exit_at": exit_event.occurred_at if exit_event else None, "qr_payload": qr_payload}


def _authorization_out(row: VisitorAuthorization, qr_payload: str | None = None) -> dict[str, Any]:
    return {"id": row.id, "authorization_code": row.authorization_code, "society_id": row.society_id,
        "flat_id": row.flat_id, "flat_label": _flat_label(row.flat), "resident_name": row.resident.user.name,
        "visitor_name": row.visitor_name, "visitor_phone": row.visitor_phone,
        "relationship_label": row.relationship_label, "purpose": row.purpose,
        "valid_from": row.valid_from, "valid_until": row.valid_until,
        "status": _visitor_status(row), "created_at": row.created_at, "qr_payload": qr_payload}


def _request_out(row: VisitorRequest) -> dict[str, Any]:
    entry = next((event for event in row.events if event.event_type == "entry"), None)
    exit_event = next((event for event in row.events if event.event_type == "exit"), None)
    return {"id": row.id, "request_code": row.request_code, "society_id": row.society_id,
        "flat_id": row.flat_id, "flat_label": _flat_label(row.flat), "resident_profile_id": row.resident_profile_id,
        "resident_name": row.resident.user.name, "requested_by_name": row.requested_by.name,
        "visitor_name": row.visitor_name, "visitor_phone": row.visitor_phone,
        "relationship_label": row.relationship_label, "purpose": row.purpose,
        "status": _visitor_status(row), "decision_by_name": row.decision_by.name if row.decision_by else None,
        "decision_note": row.decision_note, "created_at": row.created_at, "decided_at": row.decided_at,
        "expires_at": row.expires_at, "entry_at": entry.occurred_at if entry else None,
        "exit_at": exit_event.occurred_at if exit_event else None}


def _resident_or_society_filter(query, user: dict[str, Any], model):
    if user["role"] == "resident":
        return query.join(ResidentProfile, model.resident_profile_id == ResidentProfile.id).where(ResidentProfile.user_id == user["id"])
    if user["role"] == "society_admin":
        return query.where(model.society_id == user["society_id"])
    if user["role"] == "super_admin":
        return query
    raise HTTPException(status_code=403, detail="Your role cannot access visitor management.")


def _visitor_admin_scope(society_id: int, user: dict[str, Any], db: Session) -> None:
    if user["role"] not in {"society_admin", "super_admin"}:
        raise HTTPException(status_code=403, detail="Only society administrators can verify visitor entry and exit.")
    require_society_access(society_id, user, db)


@app.post("/api/visitors/passes", response_model=VisitorPassOut, status_code=status.HTTP_201_CREATED)
def create_visitor_pass(payload: VisitorPassCreate, user: dict[str, Any] = Depends(require_resident),
                        db: Session = Depends(get_db)) -> dict[str, Any]:
    flat, society, profile = _visitor_profile_for_flat(payload.flat_id, user, db)
    starts_at = _as_utc(payload.visit_at)
    now = datetime.now(timezone.utc)
    if starts_at < now - timedelta(minutes=5):
        raise HTTPException(status_code=422, detail="Visitor pass start time cannot be in the past.")
    token = secrets.token_urlsafe(40)
    created_at = utcnow()
    row = VisitorPass(pass_code=f"VP-{uuid.uuid4().hex[:10].upper()}", token_hash=_hash_secret(token),
        society_id=society.id, flat_id=flat.id, resident_profile_id=profile.id,
        visitor_name=payload.visitor_name.strip(), visitor_phone=payload.visitor_phone,
        relationship_label=payload.relationship_label.strip(), purpose=payload.purpose.strip(),
        starts_at=starts_at, expires_at=starts_at + timedelta(minutes=payload.valid_minutes), status="approved", created_at=created_at)
    db.add(row)
    db.commit()
    db.refresh(row)
    return _pass_out(row, token) | {"qr_svg": _visitor_qr_svg(token)}


@app.get("/api/visitors/passes", response_model=list[VisitorPassOut])
def list_visitor_passes(status_filter: str | None = None, limit: int = 100, offset: int = 0,
                        user: dict[str, Any] = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    if status_filter and status_filter not in {"approved", "used", "revoked", "expired"}:
        raise HTTPException(status_code=422, detail="Unknown visitor pass status.")
    query = _resident_or_society_filter(select(VisitorPass).order_by(VisitorPass.created_at.desc()), user, VisitorPass)
    rows = db.scalars(query.limit(min(max(limit, 1), 200)).offset(max(offset, 0))).unique().all()
    result = [_pass_out(row) for row in rows]
    return [row for row in result if row["status"] == status_filter] if status_filter else result


@app.delete("/api/visitors/passes/{pass_id}", response_model=VisitorPassOut)
def revoke_visitor_pass(pass_id: int, user: dict[str, Any] = Depends(require_resident),
                        db: Session = Depends(get_db)) -> dict[str, Any]:
    row = db.get(VisitorPass, pass_id)
    if not row:
        raise HTTPException(status_code=404, detail="Visitor pass was not found.")
    if row.resident.user_id != user["id"]:
        raise HTTPException(status_code=403, detail="Residents can revoke only their own passes.")
    if row.status != "approved" or any(event.event_type == "entry" for event in row.events):
        raise HTTPException(status_code=409, detail="Only an unused, unexpired pass can be revoked.")
    row.status = "revoked"
    row.revoked_at = utcnow()
    db.commit()
    db.refresh(row)
    return _pass_out(row)


@app.post("/api/visitors/authorizations", response_model=VisitorAuthorizationOut, status_code=status.HTTP_201_CREATED)
def create_visitor_authorization(payload: VisitorAuthorizationCreate, user: dict[str, Any] = Depends(require_resident),
                                 db: Session = Depends(get_db)) -> dict[str, Any]:
    flat, society, profile = _visitor_profile_for_flat(payload.flat_id, user, db)
    valid_from, valid_until = _as_utc(payload.valid_from), _as_utc(payload.valid_until)
    if valid_until <= datetime.now(timezone.utc):
        raise HTTPException(status_code=422, detail="Recurring authorization must end in the future.")
    token = secrets.token_urlsafe(40)
    row = VisitorAuthorization(authorization_code=f"VA-{uuid.uuid4().hex[:10].upper()}", token_hash=_hash_secret(token),
        society_id=society.id, flat_id=flat.id, resident_profile_id=profile.id,
        visitor_name=payload.visitor_name.strip(), visitor_phone=payload.visitor_phone,
        relationship_label=payload.relationship_label.strip(), purpose=payload.purpose.strip(),
        valid_from=valid_from, valid_until=valid_until, status="active", created_at=utcnow())
    db.add(row)
    db.commit()
    db.refresh(row)
    return _authorization_out(row, token) | {"qr_svg": _visitor_qr_svg(token)}


@app.get("/api/visitors/authorizations", response_model=list[VisitorAuthorizationOut])
def list_visitor_authorizations(status_filter: str | None = None, limit: int = 100, offset: int = 0,
                                user: dict[str, Any] = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    if status_filter and status_filter not in {"active", "revoked", "expired", "scheduled"}:
        raise HTTPException(status_code=422, detail="Unknown authorization status.")
    query = _resident_or_society_filter(select(VisitorAuthorization).order_by(VisitorAuthorization.created_at.desc()), user, VisitorAuthorization)
    rows = db.scalars(query.limit(min(max(limit, 1), 200)).offset(max(offset, 0))).unique().all()
    result = [_authorization_out(row) for row in rows]
    return [row for row in result if row["status"] == status_filter] if status_filter else result


@app.delete("/api/visitors/authorizations/{authorization_id}", response_model=VisitorAuthorizationOut)
def revoke_visitor_authorization(authorization_id: int, user: dict[str, Any] = Depends(require_resident),
                                 db: Session = Depends(get_db)) -> dict[str, Any]:
    row = db.get(VisitorAuthorization, authorization_id)
    if not row:
        raise HTTPException(status_code=404, detail="Recurring visitor authorization was not found.")
    if row.resident.user_id != user["id"]:
        raise HTTPException(status_code=403, detail="Residents can revoke only their own authorizations.")
    if row.status != "active" or _as_utc(row.valid_until) <= datetime.now(timezone.utc):
        raise HTTPException(status_code=409, detail="Only an active recurring authorization can be revoked.")
    row.status = "revoked"
    row.revoked_at = utcnow()
    db.commit()
    db.refresh(row)
    return _authorization_out(row)


@app.post("/api/visitors/requests", response_model=VisitorRequestOut, status_code=status.HTTP_201_CREATED)
def create_walkin_request(payload: VisitorRequestCreate, user: dict[str, Any] = Depends(require_society_admin_or_super),
                          db: Session = Depends(get_db)) -> dict[str, Any]:
    flat = db.get(Flat, payload.flat_id)
    profile = db.get(ResidentProfile, payload.resident_profile_id)
    if not flat or not profile:
        raise HTTPException(status_code=404, detail="Flat or resident profile was not found.")
    society_id = flat.floor.wing.building.society_id
    _visitor_admin_scope(society_id, user, db)
    if profile.society_id != society_id or profile.membership.status != "active":
        raise HTTPException(status_code=403, detail="The resident profile must be active in this flat’s society.")
    occupant = db.scalar(select(FlatOccupancy.id).where(FlatOccupancy.flat_id == flat.id,
                                FlatOccupancy.user_id == profile.user_id, FlatOccupancy.status == "active"))
    if not occupant:
        raise HTTPException(status_code=403, detail="The selected resident is not an active occupant of this flat.")
    now = utcnow()
    row = VisitorRequest(request_code=f"WR-{uuid.uuid4().hex[:10].upper()}", society_id=society_id,
        flat_id=flat.id, resident_profile_id=profile.id, requested_by_id=user["id"],
        visitor_name=payload.visitor_name.strip(), visitor_phone=payload.visitor_phone,
        relationship_label=payload.relationship_label.strip(), purpose=payload.purpose.strip(),
        status="pending", created_at=now, expires_at=now + timedelta(hours=2))
    db.add(row)
    db.commit()
    db.refresh(row)
    return _request_out(row)


@app.get("/api/visitors/requests", response_model=list[VisitorRequestOut])
def list_visitor_requests(status_filter: str | None = None, limit: int = 100, offset: int = 0,
                          user: dict[str, Any] = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    if status_filter and status_filter not in {"pending", "approved", "denied", "expired", "revoked"}:
        raise HTTPException(status_code=422, detail="Unknown walk-in request status.")
    query = _resident_or_society_filter(select(VisitorRequest).order_by(VisitorRequest.created_at.desc()), user, VisitorRequest)
    rows = db.scalars(query.limit(min(max(limit, 1), 200)).offset(max(offset, 0))).unique().all()
    result = [_request_out(row) for row in rows]
    return [row for row in result if row["status"] == status_filter] if status_filter else result


@app.patch("/api/visitors/requests/{request_id}/decision", response_model=VisitorRequestOut)
def decide_walkin_request(request_id: int, payload: VisitorDecisionInput,
                          user: dict[str, Any] = Depends(require_resident), db: Session = Depends(get_db)) -> dict[str, Any]:
    row = db.get(VisitorRequest, request_id)
    if not row:
        raise HTTPException(status_code=404, detail="Walk-in visitor request was not found.")
    if row.resident.user_id != user["id"]:
        raise HTTPException(status_code=403, detail="Residents can decide only requests addressed to them.")
    if _visitor_status(row) != "pending":
        raise HTTPException(status_code=409, detail="Only a pending, unexpired request can be decided.")
    row.status = "approved" if payload.decision == "approve" else "denied"
    row.decision_by_id = user["id"]
    row.decision_note = payload.note
    row.decided_at = utcnow()
    db.commit()
    db.refresh(row)
    return _request_out(row)


@app.post("/api/visitors/verify", response_model=VisitorEventOut, status_code=status.HTTP_201_CREATED)
def verify_visitor(payload: VisitorVerifyInput, user: dict[str, Any] = Depends(require_society_admin_or_super),
                   db: Session = Depends(get_db)) -> dict[str, Any]:
    source: VisitorPass | VisitorRequest | VisitorAuthorization
    cycle: str | None = None
    if payload.request_id is not None:
        source = db.scalar(select(VisitorRequest).where(VisitorRequest.id == payload.request_id).with_for_update())
        if not source:
            raise HTTPException(status_code=404, detail="Walk-in visitor request was not found.")
        _visitor_admin_scope(source.society_id, user, db)
        source_status = _visitor_status(source)
        prior_entry = db.scalar(select(VisitorEvent.id).where(VisitorEvent.visitor_request_id == source.id,
            VisitorEvent.event_type == "entry"))
        if source_status != "approved" and not (payload.event_type == "exit" and source_status == "expired" and prior_entry):
            raise HTTPException(status_code=409, detail=f"Walk-in request is {source_status}; resident approval is required before entry.")
        event_fk = {"visitor_request_id": source.id}
    else:
        token_hash = _hash_secret(payload.credential or "")
        source = db.scalar(select(VisitorPass).where(VisitorPass.token_hash == token_hash).with_for_update())
        if source:
            _visitor_admin_scope(source.society_id, user, db)
            source_status = _visitor_status(source)
            event_fk = {"visitor_pass_id": source.id}
            prior_entry = db.scalar(select(VisitorEvent.id).where(VisitorEvent.visitor_pass_id == source.id,
                VisitorEvent.event_type == "entry"))
            if source_status == "revoked" or (source_status == "expired" and not (payload.event_type == "exit" and prior_entry)):
                raise HTTPException(status_code=410, detail=f"Visitor pass is {source_status}.")
            if payload.event_type == "entry" and source_status == "used":
                raise HTTPException(status_code=409, detail="This one-time visitor pass has already been used.")
            if payload.event_type == "entry" and _as_utc(source.starts_at) > datetime.now(timezone.utc):
                raise HTTPException(status_code=409, detail="This visitor pass is not valid yet.")
        else:
            source = db.scalar(select(VisitorAuthorization).where(VisitorAuthorization.token_hash == token_hash).with_for_update())
            if not source:
                raise HTTPException(status_code=404, detail="Visitor QR credential is invalid.")
            _visitor_admin_scope(source.society_id, user, db)
            source_status = _visitor_status(source)
            event_fk = {"authorization_id": source.id}
            open_entries = db.scalars(select(VisitorEvent).where(VisitorEvent.authorization_id == source.id,
                VisitorEvent.event_type == "entry").order_by(VisitorEvent.occurred_at.desc())).all()
            entry_ids = {event.visit_cycle for event in open_entries}
            closed_cycles = set(db.scalars(select(VisitorEvent.visit_cycle).where(
                VisitorEvent.authorization_id == source.id, VisitorEvent.event_type == "exit")).all())
            open_cycles = [value for value in entry_ids if value not in closed_cycles]
            if payload.event_type == "entry":
                if source_status != "active":
                    raise HTTPException(status_code=410, detail=f"Recurring authorization is {source_status}.")
                if open_cycles:
                    raise HTTPException(status_code=409, detail="This recurring visitor already has an open visit; record exit first.")
                cycle = str(uuid.uuid4())
            else:
                if not open_cycles:
                    raise HTTPException(status_code=410 if source_status != "active" else 409,
                        detail=f"Recurring authorization is {source_status}." if source_status != "active" else "No open entry exists for this recurring visitor.")
                cycle = open_cycles[0]

    _visitor_admin_scope(source.society_id, user, db)
    existing_event = db.scalar(select(VisitorEvent.id).where(
        VisitorEvent.event_type == payload.event_type,
        *([VisitorEvent.visitor_pass_id == source.id] if isinstance(source, VisitorPass) else
          [VisitorEvent.visitor_request_id == source.id] if isinstance(source, VisitorRequest) else
          [VisitorEvent.authorization_id == source.id, VisitorEvent.visit_cycle == cycle])))
    if existing_event:
        raise HTTPException(status_code=409, detail=f"Visitor {payload.event_type} has already been recorded.")
    if payload.event_type == "exit":
        if isinstance(source, (VisitorPass, VisitorRequest)):
            entry = db.scalar(select(VisitorEvent.id).where(
                VisitorEvent.event_type == "entry",
                VisitorEvent.visitor_pass_id == source.id if isinstance(source, VisitorPass) else VisitorEvent.visitor_request_id == source.id))
        else:
            entry = db.scalar(select(VisitorEvent.id).where(VisitorEvent.authorization_id == source.id,
                VisitorEvent.visit_cycle == cycle, VisitorEvent.event_type == "entry"))
        if not entry:
            raise HTTPException(status_code=409, detail="Visitor entry must be recorded before exit.")
    row = VisitorEvent(society_id=source.society_id, flat_id=source.flat_id, **event_fk,
        visit_cycle=cycle, event_type=payload.event_type, visitor_name=source.visitor_name,
        verified_by_id=user["id"], occurred_at=utcnow())
    db.add(row)
    if isinstance(source, VisitorPass) and payload.event_type == "entry":
        source.status = "used"
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=f"Visitor {payload.event_type} was already recorded.") from exc
    db.refresh(row)
    return {"id": row.id, "society_id": row.society_id, "flat_id": row.flat_id,
        "flat_label": _flat_label(source.flat), "visitor_name": row.visitor_name,
        "event_type": row.event_type, "occurred_at": row.occurred_at,
        "verified_by_name": user["name"], "visit_cycle": row.visit_cycle}


@app.get("/api/visitors/events", response_model=list[VisitorEventOut])
def list_visitor_events(visitor_name: str | None = None, limit: int = 200, offset: int = 0,
                        user: dict[str, Any] = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    query = select(VisitorEvent).order_by(VisitorEvent.occurred_at.desc())
    if user["role"] == "resident":
        profile_ids = select(ResidentProfile.id).where(ResidentProfile.user_id == user["id"])
        query = query.where(or_(VisitorEvent.visitor_pass_id.in_(select(VisitorPass.id).where(VisitorPass.resident_profile_id.in_(profile_ids))),
                                VisitorEvent.visitor_request_id.in_(select(VisitorRequest.id).where(VisitorRequest.resident_profile_id.in_(profile_ids))),
                                VisitorEvent.authorization_id.in_(select(VisitorAuthorization.id).where(VisitorAuthorization.resident_profile_id.in_(profile_ids)))))
    elif user["role"] == "society_admin":
        query = query.where(VisitorEvent.society_id == user["society_id"])
    elif user["role"] != "super_admin":
        raise HTTPException(status_code=403, detail="Your role cannot access visitor history.")
    if visitor_name:
        query = query.where(VisitorEvent.visitor_name.ilike(f"%{visitor_name.strip()}%"))
    rows = db.scalars(query.limit(min(max(limit, 1), 500)).offset(max(offset, 0))).all()
    return [{"id": row.id, "society_id": row.society_id, "flat_id": row.flat_id,
        "flat_label": _flat_label(row.visitor_pass.flat if row.visitor_pass else row.visitor_request.flat if row.visitor_request else row.authorization.flat),
        "visitor_name": row.visitor_name, "event_type": row.event_type, "occurred_at": row.occurred_at,
        "verified_by_name": row.verified_by.name, "visit_cycle": row.visit_cycle} for row in rows]
