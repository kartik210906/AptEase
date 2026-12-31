from sqlalchemy import select

from backend.database import SessionLocal
from backend.models import Complaint, Society, User, utcnow
from backend.main import password_hasher
from backend.tests.test_society_management import admin_headers


def resident_session(client, email):
    response = client.post("/api/auth/register", json={"name": email.split("@")[0].title(), "email": email,
        "password": "ResidentPassword123", "role": "resident"})
    assert response.status_code == 201, response.text
    return response.json()


def complaint_context(client, suffix="first"):
    with SessionLocal() as db:
        society = Society(name=f"Complaint Society {suffix}", slug=f"complaint-society-{suffix}", created_at=utcnow())
        db.add(society)
        db.commit()
        society_id = society.id
    admin = admin_headers(client, society_id, email=f"admin-{suffix}@example.test")
    building = client.post(f"/api/societies/{society_id}/buildings", headers=admin, json={"name": "Tower"}).json()
    wing = client.post(f"/api/buildings/{building['id']}/wings", headers=admin, json={"name": "A"}).json()
    floor = client.post(f"/api/wings/{wing['id']}/floors", headers=admin,
                        json={"level_number": 1, "label": "First", "flat_capacity": 3}).json()
    flat = client.post(f"/api/floors/{floor['id']}/flats", headers=admin, json={"unit_number": "A-101"}).json()
    resident = resident_session(client, f"resident-{suffix}@example.test")
    assigned = client.post(f"/api/flats/{flat['id']}/occupants", headers=admin,
        json={"user_id": resident["user"]["id"], "occupancy_role": "owner"})
    assert assigned.status_code == 201, assigned.text
    return society_id, flat["id"], admin, {"Authorization": f"Bearer {resident['access_token']}"}


def create_complaint(client, resident_headers, flat_id, title="Water leak in bathroom"):
    categories = client.get("/api/complaints/categories", headers=resident_headers)
    assert categories.status_code == 200 and categories.json()
    response = client.post("/api/complaints", headers=resident_headers, json={"flat_id": flat_id,
        "category_id": categories.json()[0]["id"], "title": title,
        "description": "Water is leaking from the bathroom ceiling pipe and needs repair."})
    assert response.status_code == 201, response.text
    return response.json()


def test_end_to_end_complaint_lifecycle_and_history(client):
    society_id, flat_id, admin, resident = complaint_context(client, "lifecycle")
    complaint = create_complaint(client, resident, flat_id)
    complaint_id = complaint["id"]
    assert complaint["status"] == "submitted" and complaint["society_id"] == society_id
    assert complaint["complaint_number"].startswith("AE-")
    assert [row["id"] for row in client.get("/api/complaints", headers=resident).json()] == [complaint_id]
    assert client.patch(f"/api/complaints/{complaint_id}/status", headers=admin, json={"status": "closed"}).status_code == 409

    listed = client.get("/api/complaints?status_filter=submitted&search=water", headers=admin)
    assert listed.status_code == 200 and listed.json()[0]["id"] == complaint_id
    assignment = client.post(f"/api/complaints/{complaint_id}/assign", headers=admin,
                             json={"assigned_staff_name": "Maintenance Team", "note": "Morning shift"})
    assert assignment.status_code == 200 and assignment.json()["status"] == "assigned"
    progressed = client.patch(f"/api/complaints/{complaint_id}/status", headers=admin,
                              json={"status": "in_progress", "note": "Technician is inspecting the pipe."})
    assert progressed.status_code == 200
    update = client.post(f"/api/complaints/{complaint_id}/updates", headers=admin,
                         json={"body": "Replacement valve has been installed."})
    assert update.status_code == 201
    resolution = client.post(f"/api/complaints/{complaint_id}/resolve", headers=admin,
                             json={"summary": "Replaced the damaged pipe joint and tested the line."})
    assert resolution.status_code == 200 and resolution.json()["status"] == "resolved"
    resident_detail = client.get(f"/api/complaints/{complaint_id}", headers=resident)
    assert resident_detail.status_code == 200
    assert any(row["body"] == "Replacement valve has been installed." for row in resident_detail.json()["updates"])
    reopened = client.post(f"/api/complaints/{complaint_id}/reopen", headers=resident,
                           json={"reason": "Water is still leaking after the repair."})
    assert reopened.status_code == 200 and reopened.json()["status"] == "reopened"
    resolved_again = client.post(f"/api/complaints/{complaint_id}/resolve", headers=admin,
                                 json={"summary": "Sealed the joint again and verified the repair."})
    assert resolved_again.status_code == 200
    accepted = client.post(f"/api/complaints/{complaint_id}/resolution/accept", headers=resident)
    assert accepted.status_code == 200 and accepted.json()["status"] == "closed"
    feedback = client.post(f"/api/complaints/{complaint_id}/feedback", headers=resident,
                           json={"rating": 5, "comment": "The repair is holding."})
    assert feedback.status_code == 201, feedback.text
    assert client.post(f"/api/complaints/{complaint_id}/feedback", headers=resident, json={"rating": 4}).status_code == 409
    assert client.get("/api/complaints/stats", headers=admin).json()["closed"] == 1
    with SessionLocal() as db:
        stored = db.scalar(select(Complaint).where(Complaint.id == complaint_id))
        assert stored and stored.status == "closed" and len(stored.updates) >= 7


def test_attachment_validation_and_society_isolation(client):
    society_id, flat_id, admin, resident = complaint_context(client, "attachments")
    complaint = create_complaint(client, resident, flat_id, "Broken corridor light")
    complaint_id = complaint["id"]
    valid = client.post(f"/api/complaints/{complaint_id}/attachments", headers=resident,
                        files={"file": ("photo.png", b"\x89PNG\r\n\x1a\n" + b"sample", "image/png")})
    assert valid.status_code == 201, valid.text
    content = client.get(f"/api/complaints/attachments/{valid.json()['id']}/content", headers=resident)
    assert content.status_code == 200 and content.content.startswith(b"\x89PNG")
    spoofed = client.post(f"/api/complaints/{complaint_id}/attachments", headers=resident,
                          files={"file": ("not-image.png", b"not an image", "image/png")})
    assert spoofed.status_code == 415
    oversized = client.post(f"/api/complaints/{complaint_id}/attachments", headers=resident,
                            files={"file": ("large.png", b"x" * (5 * 1024 * 1024 + 1), "image/png")})
    assert oversized.status_code == 413
    assert client.get(f"/api/complaints/{complaint_id}", headers=admin).status_code == 200

    other_society, _, other_admin, other_resident = complaint_context(client, "isolated")
    assert other_society != society_id
    assert client.get(f"/api/complaints/{complaint_id}", headers=other_admin).status_code == 403
    assert client.get(f"/api/complaints/{complaint_id}", headers=other_resident).status_code == 403
    assert client.get(f"/api/complaints/attachments/{valid.json()['id']}/content", headers=other_resident).status_code == 403


def test_nonmember_cannot_submit_or_view_and_admin_assignment_checks_membership(client):
    _, flat_id, admin, _ = complaint_context(client, "permissions")
    outsider = resident_session(client, "outsider@example.test")
    outsider_headers = {"Authorization": f"Bearer {outsider['access_token']}"}
    categories = client.get("/api/complaints/categories", headers=outsider_headers).json()
    rejected = client.post("/api/complaints", headers=outsider_headers, json={"flat_id": flat_id,
        "category_id": categories[0]["id"], "title": "Cannot access unit", "description": "I am not a member of that flat."})
    assert rejected.status_code == 403
    complaint = create_complaint(client, _, flat_id, "Assigned staff validation")
    assert client.post(f"/api/complaints/{complaint['id']}/assign", headers=admin,
        json={"assigned_staff_id": outsider["user"]["id"]}).status_code == 403
