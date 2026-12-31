from datetime import datetime, timedelta, timezone

import jwt
from sqlalchemy import select

from backend import main
from backend.database import SessionLocal
from backend.models import AuthSession, PasswordResetToken, RefreshToken, User, utcnow
from backend.tests.conftest import create_society, create_super_admin


def register_resident(client, email="resident@example.test"):
    result = client.post("/api/auth/register", json={
        "name": "Test Resident", "email": email, "password": "CorrectHorse42", "role": "resident",
    })
    assert result.status_code == 201, result.text
    return result


def login(client, email, role="resident", password="CorrectHorse42", **extra):
    return client.post("/api/auth/login", json={"email": email, "password": password, "role": role, **extra})


def test_register_login_and_invalid_credentials(client):
    result = register_resident(client)
    assert result.json()["user"]["role"] == "resident"
    assert result.json()["expires_in"] <= 15 * 60
    assert result.cookies.get("aptease_refresh")
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == "resident@example.test"))
        assert user.password_hash.startswith("$argon2")
    assert login(client, "resident@example.test", password="wrong-password").status_code == 401
    assert login(client, "resident@example.test", role="society_admin").status_code == 401
    assert login(client, "resident@example.test").status_code == 200


def test_expired_access_can_refresh(client):
    register_resident(client, "expired@example.test")
    session = login(client, "expired@example.test").json()
    claims = jwt.decode(session["access_token"], main.JWT_SECRET, algorithms=["HS256"], audience=main.JWT_AUDIENCE, issuer=main.JWT_ISSUER)
    claims["exp"] = datetime.now(timezone.utc) - timedelta(seconds=3)
    expired = jwt.encode(claims, main.JWT_SECRET, algorithm="HS256")
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401
    refreshed = client.post("/api/auth/refresh")
    assert refreshed.status_code == 200
    assert refreshed.json()["access_token"] != session["access_token"]
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {refreshed.json()['access_token']}"}).status_code == 200


def test_refresh_rotation_replay_revokes_session(client):
    register_resident(client, "rotation@example.test")
    old_refresh = client.cookies.get("aptease_refresh")
    first = client.post("/api/auth/refresh")
    assert first.status_code == 200
    new_refresh = client.cookies.get("aptease_refresh")
    assert new_refresh and new_refresh != old_refresh
    with SessionLocal() as db:
        old_row = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == main._hash_secret(old_refresh)))
        assert old_row and old_row.revoked_at and old_row.replaced_by_hash == main._hash_secret(new_refresh)
    replay = client.post("/api/auth/refresh", cookies={"aptease_refresh": old_refresh})
    assert replay.status_code == 401
    with SessionLocal() as db:
        auth_session = db.scalar(select(AuthSession).where(AuthSession.id == old_row.session_id))
        assert auth_session.revoked_at is not None


def test_logout_revokes_access_and_refresh(client):
    register_resident(client, "logout@example.test")
    session = login(client, "logout@example.test").json()
    token = client.cookies.get("aptease_refresh")
    response = client.post("/api/auth/logout", headers={"Authorization": f"Bearer {session['access_token']}"})
    assert response.status_code == 204
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {session['access_token']}"}).status_code == 401
    assert client.post("/api/auth/refresh", cookies={"aptease_refresh": token}).status_code == 401


def test_reset_tokens_are_one_time_and_reset_revokes_sessions(client):
    register_resident(client, "reset@example.test")
    old_session = login(client, "reset@example.test").json()
    requested = client.post("/api/auth/forgot-password", json={"email": "reset@example.test"})
    token = requested.json()["reset_token"]
    assert client.post("/api/auth/reset-password", json={"token": "x" * 40, "password": "NewPassword987"}).status_code == 400
    with SessionLocal() as db:
        reset_row = db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == main._hash_secret(token)))
        reset_row.expires_at = utcnow() - timedelta(minutes=1)
        db.commit()
    assert client.post("/api/auth/reset-password", json={"token": token, "password": "NewPassword987"}).status_code == 400
    token = client.post("/api/auth/forgot-password", json={"email": "reset@example.test"}).json()["reset_token"]
    changed = client.post("/api/auth/reset-password", json={"token": token, "password": "NewPassword987"})
    assert changed.status_code == 200
    assert client.post("/api/auth/reset-password", json={"token": token, "password": "OtherPassword321"}).status_code == 400
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {old_session['access_token']}"}).status_code == 401
    assert login(client, "reset@example.test", password="CorrectHorse42").status_code == 401
    assert login(client, "reset@example.test", password="NewPassword987").status_code == 200


def test_society_admin_is_approved_and_isolated(client):
    society_one = create_society("North House", "north-house")
    society_two = create_society("South House", "south-house")
    create_super_admin()
    super_session = login(client, "platform@example.test", role="super_admin", password="SafePassword123").json()
    pending = client.post("/api/auth/register", json={
        "name": "Committee Admin", "email": "committee@example.test", "password": "AdminPassword123",
        "role": "society_admin", "society_id": society_one,
    })
    assert pending.status_code == 201 and pending.json()["pending_approval"] is True
    assert login(client, "committee@example.test", role="society_admin", password="AdminPassword123").status_code == 403
    approved = client.post(f"/api/super-admin/societies/{society_one}/memberships", headers={
        "Authorization": f"Bearer {super_session['access_token']}"
    }, json={"user_id": pending.json()["user"]["id"], "role": "society_admin"})
    assert approved.status_code == 201
    admin_session = login(client, "committee@example.test", role="society_admin", password="AdminPassword123").json()
    admin_headers = {"Authorization": f"Bearer {admin_session['access_token']}"}
    assert client.get(f"/api/societies/{society_one}", headers=admin_headers).status_code == 200
    assert client.get(f"/api/societies/{society_two}", headers=admin_headers).status_code == 403
    assert client.get(f"/api/societies/{society_one}", headers={"Authorization": f"Bearer {super_session['access_token']}"}).status_code == 200


def test_resident_role_cannot_access_admin_api_or_impersonate_state(client):
    resident = register_resident(client, "scope@example.test").json()
    resident_headers = {"Authorization": f"Bearer {resident['access_token']}", "X-Resident-Id": "somebody-else"}
    society_id = create_society("Role Gate House", "role-gate-house")
    assert client.get(f"/api/societies/{society_id}", headers=resident_headers).status_code == 403
    saved = client.put("/api/resident/state/complaints", headers=resident_headers, json={"value": [{"id": "mine"}]})
    assert saved.status_code == 200
    assert client.get("/api/resident/state/complaints", headers=resident_headers).json()["value"] == [{"id": "mine"}]


def test_super_admin_is_not_publicly_registerable(client):
    result = client.post("/api/auth/register", json={
        "name": "Nope", "email": "nope@example.test", "password": "SafePassword123", "role": "super_admin",
    })
    assert result.status_code == 422
