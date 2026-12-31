# AptEase FastAPI authentication and society API

The API uses SQLAlchemy. PostgreSQL is supported with the psycopg 3 driver; SQLite remains the local and test default. Alembic migrations run automatically at FastAPI startup; they can also be run explicitly from the repository root.

```powershell
python -m pip install -r backend/requirements.txt
python -m alembic -c backend/alembic.ini upgrade head
npm run dev:api
```

To use PostgreSQL, configure `APTEASE_DATABASE_URL` before starting the API, for example `postgresql+psycopg://aptease:password@localhost:5432/aptease`. The shorter `postgres://` and `postgresql://` forms are normalized to psycopg 3. Run `python -m alembic -c backend/alembic.ini upgrade head` against the same URL before serving. The API listens at `http://127.0.0.1:8000`; Swagger docs are at `/docs`; OpenAPI JSON is at `/openapi.json`; health is `/api/health`. SQLite defaults to `backend/data/aptease.sqlite3`; set `APTEASE_DB_PATH` or `APTEASE_DATABASE_URL` to choose a database.

## Authentication and tokens

- Passwords use Argon2id (`argon2-cffi`). Existing PBKDF2 accounts are verified once and rehashed to Argon2id after a successful login.
- Access tokens are signed HS256 JWTs with a 15-minute default lifetime and issuer/audience validation.
- Refresh tokens are random opaque values in an HttpOnly, SameSite=Lax cookie. Only SHA-256 token hashes are stored in SQLite. Rotation revokes the prior token; replay revokes the full session.
- Password reset tokens are one-time, expire after 30 minutes by default, and only their hashes are stored. No email provider is configured. In development, `POST /api/auth/forgot-password` returns a `reset_token`; set `APTEASE_EXPOSE_RESET_TOKEN=false` to hide it. Production never returns the token.
- `POST /api/auth/logout` revokes the server session and refresh tokens, then clears the cookie. Password reset revokes all existing sessions for the user.
- Configure `APTEASE_JWT_SECRET` to a unique secret of at least 32 characters. `APTEASE_ENV=production` requires this minimum and enables Secure refresh cookies. Access lifetime, refresh lifetime, and reset lifetime can be set with `APTEASE_ACCESS_TOKEN_MINUTES`, `APTEASE_REFRESH_TOKEN_DAYS`, and `APTEASE_RESET_TOKEN_MINUTES`.

## Roles and society access

Role codes are `resident`, `society_admin`, and `super_admin`. Super Admin registration is disabled. Create the first platform admin interactively after migrations:

```powershell
python -m backend.cli create-super-admin
```

Society Admin self-registration requires an existing society ID and creates a pending membership. Only Super Admin can create societies and approve/assign memberships. Society-scoped endpoints verify the active membership against the signed session and route society ID. A client-supplied role, `X-Resident-Id`, or changed society ID does not grant access.

Existing legacy admin accounts were migrated to pending Society Admin memberships in private placeholder societies, so they must be assigned to a real society by Super Admin before admin login is allowed. Existing legacy access sessions were revoked. Existing resident data was preserved; resident accounts can sign in with their existing password and get Argon2 rehash on success.

## Endpoints

| Method | Path | Access | Purpose |
|---|---|---|---|
| POST | `/api/auth/register` | Public; resident or society_admin only | Create a resident account or pending Society Admin membership |
| POST | `/api/auth/login` | Public | Login with email, password, role and optional society ID |
| POST | `/api/auth/refresh` | Refresh cookie | Rotate the refresh token and issue a new access JWT |
| POST | `/api/auth/logout` | Current access or refresh cookie | Revoke the session and clear cookie |
| GET | `/api/auth/me` | Authenticated | Return backend-verified role and active society scope |
| POST | `/api/auth/forgot-password` | Public | Prepare a reset token; response stays generic for unknown emails |
| POST | `/api/auth/reset-password` | Public, one-time token | Change password and revoke existing sessions |
| GET/PUT | `/api/resident/state/{module}` | Resident | Read/write the signed-in resident's module state |
| GET | `/api/societies/{society_id}` | Society Admin of that society or Super Admin | Read society identity |
| POST | `/api/super-admin/societies` | Super Admin | Create a society |
| POST | `/api/super-admin/societies/{society_id}/memberships` | Super Admin | Approve or assign a user's society role |
| POST | `/api/registration/applications` | Public applicant | Create a draft or submitted application; returns a one-time tracking token |
| GET/PATCH | `/api/registration/applications/{application_id}` | Tracking token or Super Admin | Read the application or edit a draft / information-requested application |
| POST | `/api/registration/applications/{application_id}/submit` | Tracking token | Submit or resubmit an application |
| GET | `/api/registration/applications` | Super Admin | List applications; supports `status_filter`, `limit`, and `offset` |
| POST | `/api/registration/applications/{application_id}/review` | Super Admin | Set under review, request information, approve, or reject with a reason |
| GET/POST | `/api/societies/{society_id}/buildings` | Society Admin of that society or Super Admin | List or create buildings |
| PATCH | `/api/buildings/{building_id}` | Society Admin of that building's society or Super Admin | Update building details or active state |
| GET/POST | `/api/buildings/{building_id}/wings` | Society Admin of that society or Super Admin | List or create wings |
| PATCH | `/api/wings/{wing_id}` | Society Admin of that society or Super Admin | Update wing details or active state |
| GET/POST | `/api/wings/{wing_id}/floors` | Society Admin of that society or Super Admin | List or configure floors and flat capacity |
| PATCH | `/api/floors/{floor_id}` | Society Admin of that society or Super Admin | Update floor details and capacity |
| GET/POST | `/api/floors/{floor_id}/flats` | Society Admin of that society or Super Admin | List or create flats within configured floor capacity |
| GET/PATCH | `/api/flats/{flat_id}` | Authorized occupant or Society Admin / Super Admin | Read flat data or update/deactivate a flat (admin only) |
| GET/POST | `/api/flats/{flat_id}/occupants` | Active occupant for read; Society Admin / Super Admin for write | Read or assign owner, tenant, or family-member occupancy |
| DELETE | `/api/flats/{flat_id}/occupants/{occupancy_id}` | Society Admin of that society or Super Admin | End an occupancy and preserve its history |
| GET | `/api/societies/{society_id}/occupancy` | Society Admin of that society or Super Admin | Configured capacity, active flats, occupied and vacant totals |
| GET/POST | `/api/societies/{society_id}/residents` | Society Admin of that society or Super Admin | List profiles or create/activate a resident profile for an existing account |
| GET/PATCH | `/api/residents/{profile_id}` | Profile owner or Society Admin / Super Admin | Read or update a resident profile |
| GET | `/api/residents/me` | Resident | List the signed-in user's society profiles |
| GET | `/api/residents/me/flats` | Resident | List the signed-in user's authorized flats |
| PATCH | `/api/societies/{society_id}/memberships/{membership_id}` | Society Admin of that society or Super Admin | Activate, suspend, or revoke a resident membership |
| POST | `/api/flats/{flat_id}/invitations` | Society Admin of that society or Super Admin | Create a seven-day individual-account invitation; token returned once |
| GET | `/api/flats/{flat_id}/invitations` | Society Admin of that society or Super Admin | List invitation status without exposing tokens |
| POST | `/api/residents/invitations/accept` | Authenticated invited resident | Accept an invitation matching the signed-in account email |
| DELETE | `/api/residents/invitations/{invitation_id}` | Society Admin of that society or Super Admin | Revoke a pending invitation |

Registration status values are `draft`, `submitted`, `under_review`, `additional_info_required`, `approved`, and `rejected`. Only approval creates and activates a society and any supplied buildings, wings, floors, and flats. Rejection stores its reason and creates no society. Applicants must retain the returned `tracking_token` and send it as `X-Application-Token` for application read, edits, and submit/resubmit. The token itself is not persisted. Invitation tokens follow the same one-time-return pattern and only their hashes are stored. Resident accounts remain individual; each invited family member accepts using their own account.

Residential authorization checks the society derived from the target building, floor, flat, profile, invitation, or membership. Society Admin requests are constrained to the society attached to their server-verified session; a client-provided society ID does not grant access. Residents can inspect flats only while they have an active occupancy in them. Flat occupancy history is retained after membership ends.

## Complaint management

Migration `0003_complaint_management` creates category, complaint, assignment, update, attachment, resolution, and feedback tables and seeds active complaint categories. Complaint creation derives society and resident profile from a verified active flat occupancy; client-supplied resident or society IDs are not accepted. Residents see their own complaints, Society Admins are restricted to their assigned society, and Super Admins can view platform-wide complaints.

Statuses are `submitted`, `under_review`, `assigned`, `in_progress`, `resolved`, `closed`, and `reopened`. The backend validates transitions and records status changes, comments, progress updates, assignments, reopen reasons, and resolution records. Residents accept a resolution to close a complaint or reopen a resolved/closed complaint with a reason. Feedback is one rating per accepted resolution.

Images are limited to 5 MB and validated as JPEG, PNG, WebP, or GIF against their file signature. Their bytes are stored in the database so they persist with PostgreSQL backups. Attachment downloads repeat complaint authorization checks. Assignments support an active society member account or a staff display name; a separate staff role/model is not defined yet.

Important routes include `GET /api/complaints/categories`; resident `POST /api/complaints`, `GET /api/complaints`, `GET /api/complaints/{id}`, `POST /api/complaints/{id}/comments`, `/attachments`, `/reopen`, `/resolution/accept`, and `/feedback`; and admin `GET /api/complaints`, `/stats`, `POST /api/complaints/{id}/assign`, `PATCH /api/complaints/{id}/priority`, `/status`, and `POST /api/complaints/{id}/updates` or `/resolve`. OpenAPI at `/docs` lists each payload schema.

## Visitor management

Migration `0004_visitor_management` stores one-time visitor passes, recurring visitor authorizations, walk-in requests, and verified entry/exit events. Pass credentials are generated randomly and only their SHA-256 hashes are stored; the raw credential and SVG QR are returned once at creation. Install `backend/requirements.txt` to enable SVG QR generation. The resident frontend stores the returned credential in local browser storage so the resident can reopen the pass on the device that created it. If the QR package is unavailable, the API still returns the credential payload for a QR renderer or manual verification input.

Residents use `POST/GET /api/visitors/passes` and `DELETE /api/visitors/passes/{id}` for one-time passes; `POST/GET /api/visitors/authorizations` and `DELETE /api/visitors/authorizations/{id}` for defined-period recurring visitors; `GET /api/visitors/requests` and `PATCH /api/visitors/requests/{id}/decision` for walk-in decisions; and `GET /api/visitors/events` for movement history. Society Admins create walk-in approvals with `POST /api/visitors/requests`, view society-scoped passes, authorizations, requests and events, and record movements through `POST /api/visitors/verify`. One-time passes become used when entry is recorded. Expired, revoked, duplicate and out-of-society credentials are rejected; an already-entered visitor can still exit after the pass validity window.

The Society Admin selector endpoint `GET /api/societies/{society_id}/visitor-flats` returns active resident/flat pairs and is restricted to that society's admins or Super Admin. List endpoints support `status_filter`, `limit`, and `offset`; event history can be searched by `visitor_name`. Residents can decide only requests addressed to their own active profile. Admin verification records the verifying user and event time.

Resident-state modules (excluding complaints, which use dedicated relational endpoints): `visitors`, `maintenance-records`, `maintenance-paid`, `amenities`, `community`, `ai`, and `documents`.

Example login request:

```json
{"email":"resident@example.com","password":"your-password","role":"resident"}
```

Example Society Admin request (the API checks an active membership; the ID itself does not grant access):

```json
{"email":"manager@example.com","password":"your-password","role":"society_admin","society_id":12}
```

## Tests

```powershell
python -m pytest backend/tests -q
```

Tests cover password hashing, login failures, short-lived access expiry and refresh, refresh rotation/replay, logout revocation, reset-token expiry/reuse behavior, role restrictions, society registration review and activation, rejection without activation, residential structure capacity, owner/family occupancy, membership revocation, complaint lifecycle and transition rules, assignment, progress, resolution acceptance/reopen, feedback, attachment validation, visitor pass expiry/reuse, resident walk-in decisions, recurring authorization, verified entry/exit, and cross-society denial. PostgreSQL migration/runtime verification requires a reachable PostgreSQL service and is not run by the SQLite test suite.
