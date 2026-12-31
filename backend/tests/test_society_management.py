from sqlalchemy import select

from backend.database import SessionLocal
from backend.models import Society, User, utcnow
from backend.main import password_hasher
from backend.tests.conftest import create_super_admin


def admin_headers(client, society_id, email="society-admin@example.test"):
    with SessionLocal() as db:
        has_platform = db.scalar(select(User.id).where(User.email == "platform@example.test"))
    if not has_platform:
        create_super_admin()
    with SessionLocal() as db:
        target = db.query(User).filter(User.email == email).one_or_none()
        if target is None:
            target = User(name="Society Admin", email=email, password_hash=password_hasher.hash("AdminPassword123"), created_at=utcnow())
            db.add(target)
            db.commit()
        user_id = target.id
    platform = client.post("/api/auth/login", json={"email": "platform@example.test", "password": "SafePassword123", "role": "super_admin"}).json()
    assigned = client.post(f"/api/super-admin/societies/{society_id}/memberships",
        headers={"Authorization": f"Bearer {platform['access_token']}"},
        json={"user_id": user_id, "role": "society_admin"})
    assert assigned.status_code == 201, assigned.text
    session = client.post("/api/auth/login", json={"email": email, "password": "AdminPassword123", "role": "society_admin", "society_id": society_id})
    assert session.status_code == 200, session.text
    return {"Authorization": f"Bearer {session.json()['access_token']}"}


def super_headers(client):
    with SessionLocal() as db:
        has_platform = db.scalar(select(User.id).where(User.email == "platform@example.test"))
    if not has_platform:
        create_super_admin()
    session = client.post("/api/auth/login", json={"email": "platform@example.test", "password": "SafePassword123", "role": "super_admin"})
    assert session.status_code == 200, session.text
    return {"Authorization": f"Bearer {session.json()['access_token']}"}


def application_payload(**overrides):
    value = {
        "society_name": "Maple Residency", "slug": "maple-residency", "contact_name": "Asha Rao",
        "contact_email": "asha@example.test", "contact_phone": "+91-555-0101", "address": "12 Maple Road",
        "city": "Pune", "region": "Maharashtra", "country": "India", "postal_code": "411001",
        "structure": [{"name": "Tower A", "wings": [{"name": "East", "floors": [
            {"level_number": 1, "label": "Ground", "flat_capacity": 2, "unit_numbers": ["A-101", "A-102"]}
        ]}]}],
    }
    value.update(overrides)
    return value


def test_registration_review_reject_additional_information_and_approval(client):
    # Additional information can be supplied and resubmitted with the applicant's tracking secret.
    created = client.post("/api/registration/applications", json=application_payload(save_as_draft=True))
    assert created.status_code == 201, created.text
    application = created.json()
    token = application["tracking_token"]
    applicant_headers = {"X-Application-Token": token}
    assert client.get(f"/api/registration/applications/{application['id']}", headers=applicant_headers).status_code == 200
    assert client.get(f"/api/registration/applications/{application['id']}").status_code == 403
    submitted = client.post(f"/api/registration/applications/{application['id']}/submit", headers=applicant_headers)
    assert submitted.status_code == 200 and submitted.json()["status"] == "submitted"

    platform_headers = super_headers(client)
    review = client.post(f"/api/registration/applications/{application['id']}/review", headers=platform_headers,
                         json={"action": "additional_info_required", "note": "Please confirm the postal address."})
    assert review.status_code == 200 and review.json()["status"] == "additional_info_required"
    amended = client.patch(f"/api/registration/applications/{application['id']}", headers=applicant_headers,
                           json={"description": "Confirmed by the residents committee."})
    assert amended.status_code == 200
    assert client.post(f"/api/registration/applications/{application['id']}/submit", headers=applicant_headers).json()["status"] == "submitted"
    approved = client.post(f"/api/registration/applications/{application['id']}/review", headers=platform_headers,
                           json={"action": "approved"})
    assert approved.status_code == 200, approved.text
    data = approved.json()
    assert data["status"] == "approved" and data["society_id"]
    assert data["reviews"][0]["reviewer_name"] == "Platform Admin"
    buildings = client.get(f"/api/societies/{data['society_id']}/buildings", headers=platform_headers)
    assert buildings.status_code == 200 and buildings.json()[0]["name"] == "Tower A"
    assert client.get("/api/registration/applications", headers=platform_headers).status_code == 200

    rejected = client.post("/api/registration/applications", json=application_payload(society_name="Oak Heights", slug="oak-heights"))
    rejected_id = rejected.json()["id"]
    rejected_review = client.post(f"/api/registration/applications/{rejected_id}/review", headers=platform_headers,
                                  json={"action": "rejected", "note": "Registration documentation is incomplete."})
    assert rejected_review.status_code == 200 and rejected_review.json()["status"] == "rejected"
    assert rejected_review.json()["society_id"] is None
    with SessionLocal() as db:
        assert db.scalar(select(Society.id).where(Society.slug == "oak-heights")) is None


def test_structure_capacity_residents_and_cross_society_protection(client):
    with SessionLocal() as db:
        society = Society(name="Cedar Court", slug="cedar-court", created_at=utcnow())
        other = Society(name="Pine Court", slug="pine-court", created_at=utcnow())
        db.add_all([society, other])
        db.commit()
        society_id, other_id = society.id, other.id
    headers = admin_headers(client, society_id)
    other_headers = admin_headers(client, other_id, "other-admin@example.test")
    building = client.post(f"/api/societies/{society_id}/buildings", headers=headers, json={"name": "Tower 1"})
    assert building.status_code == 201, building.text
    wing = client.post(f"/api/buildings/{building.json()['id']}/wings", headers=headers, json={"name": "North"})
    floor = client.post(f"/api/wings/{wing.json()['id']}/floors", headers=headers,
                        json={"level_number": 1, "label": "First", "flat_capacity": 1})
    floor_id = floor.json()["id"]
    first_flat = client.post(f"/api/floors/{floor_id}/flats", headers=headers, json={"unit_number": "N-101", "max_occupants": 2})
    assert first_flat.status_code == 201, first_flat.text
    assert client.post(f"/api/floors/{floor_id}/flats", headers=headers, json={"unit_number": "N-102"}).status_code == 409
    assert client.patch(f"/api/floors/{floor_id}", headers=headers, json={"flat_capacity": 0}).status_code == 409
    assert client.get(f"/api/societies/{society_id}/buildings", headers=other_headers).status_code == 403

    resident = client.post("/api/auth/register", json={"name": "Nina Resident", "email": "nina@example.test", "password": "ResidentPassword123", "role": "resident"})
    assert resident.status_code == 201
    resident_id = resident.json()["user"]["id"]
    owner = client.post(f"/api/flats/{first_flat.json()['id']}/occupants", headers=headers,
                        json={"user_id": resident_id, "occupancy_role": "owner"})
    assert owner.status_code == 201, owner.text
    profile = client.get("/api/residents/me", headers={"Authorization": f"Bearer {resident.json()['access_token']}"})
    assert profile.status_code == 200 and profile.json()[0]["society_id"] == society_id
    invitation = client.post(f"/api/flats/{first_flat.json()['id']}/invitations", headers=headers,
                             json={"email": "family@example.test", "occupancy_role": "family_member"})
    assert invitation.status_code == 201, invitation.text
    family = client.post("/api/auth/register", json={"name": "Nina Family", "email": "family@example.test", "password": "FamilyPassword123", "role": "resident"})
    accepted = client.post("/api/residents/invitations/accept", headers={"Authorization": f"Bearer {family.json()['access_token']}"},
                           json={"token": invitation.json()["invitation_token"]})
    assert accepted.status_code == 200, accepted.text
    assert accepted.json()["occupancy_role"] == "family_member"
    summary = client.get(f"/api/societies/{society_id}/occupancy", headers=headers).json()
    assert summary == {"society_id": society_id, "configured_flat_capacity": 1, "total_flats": 1, "occupied_flats": 1, "vacant_flats": 0}
    assert client.get(f"/api/flats/{first_flat.json()['id']}", headers={"Authorization": f"Bearer {resident.json()['access_token']}"}).status_code == 200
    assert client.get(f"/api/flats/{first_flat.json()['id']}", headers={"Authorization": f"Bearer {client.post('/api/auth/register', json={'name':'Unrelated','email':'unrelated@example.test','password':'ResidentPassword123','role':'resident'}).json()['access_token']}"}).status_code == 403


def test_flat_occupant_limit_and_membership_revocation(client):
    with SessionLocal() as db:
        society = Society(name="Capacity Court", slug="capacity-court", created_at=utcnow())
        db.add(society)
        db.commit()
        society_id = society.id
    headers = admin_headers(client, society_id)
    building = client.post(f"/api/societies/{society_id}/buildings", headers=headers, json={"name": "Block"}).json()
    wing = client.post(f"/api/buildings/{building['id']}/wings", headers=headers, json={"name": "A"}).json()
    floor = client.post(f"/api/wings/{wing['id']}/floors", headers=headers, json={"level_number": 0, "label": "Ground", "flat_capacity": 1}).json()
    flat = client.post(f"/api/floors/{floor['id']}/flats", headers=headers, json={"unit_number": "A1", "max_occupants": 1}).json()
    first = client.post("/api/auth/register", json={"name":"First Resident","email":"first@example.test","password":"ResidentPassword123","role":"resident"}).json()
    second = client.post("/api/auth/register", json={"name":"Second Resident","email":"second@example.test","password":"ResidentPassword123","role":"resident"}).json()
    assigned = client.post(f"/api/flats/{flat['id']}/occupants", headers=headers, json={"user_id":first['user']['id'],"occupancy_role":"tenant"})
    assert assigned.status_code == 201
    full = client.post(f"/api/flats/{flat['id']}/occupants", headers=headers, json={"user_id":second['user']['id'],"occupancy_role":"owner"})
    assert full.status_code == 409
    membership_id = client.get(f"/api/societies/{society_id}/residents", headers=headers).json()[0]["membership_id"]
    revoked = client.patch(f"/api/societies/{society_id}/memberships/{membership_id}", headers=headers, json={"status":"revoked"})
    assert revoked.status_code == 200 and revoked.json()["membership_status"] == "revoked"
    assert client.get(f"/api/flats/{flat['id']}/occupants", headers=headers).json() == []
