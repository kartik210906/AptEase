from datetime import timedelta

from sqlalchemy import select

from backend.database import SessionLocal
from backend.models import VisitorPass, utcnow
from backend.tests.test_complaints import complaint_context


def create_pass(client, resident_headers, flat_id, name="Asha Guest"):
    response = client.post("/api/visitors/passes", headers=resident_headers, json={
        "flat_id": flat_id, "visitor_name": name, "relationship_label": "Friend", "purpose": "Dinner",
        "visit_at": (utcnow() - timedelta(minutes=1)).isoformat(), "valid_minutes": 60,
    })
    assert response.status_code == 201, response.text
    return response.json()


def test_one_time_pass_entry_exit_reuse_expiration_and_isolation(client):
    society_id, flat_id, admin, resident = complaint_context(client, "visitor-pass")
    other_society, _, other_admin, _ = complaint_context(client, "visitor-pass-other")
    assert other_society != society_id
    choices = client.get(f"/api/societies/{society_id}/visitor-flats", headers=admin)
    assert choices.status_code == 200 and choices.json()[0]["flat_id"] == flat_id
    assert client.get(f"/api/societies/{society_id}/visitor-flats", headers=other_admin).status_code == 403
    visitor_pass = create_pass(client, resident, flat_id)
    assert visitor_pass["society_id"] == society_id and visitor_pass["qr_payload"] and "<svg" in visitor_pass["qr_svg"]
    assert client.get("/api/visitors/passes", headers=resident).json()[0]["id"] == visitor_pass["id"]
    assert client.post("/api/visitors/verify", headers=resident, json={"credential": visitor_pass["qr_payload"], "event_type": "entry"}).status_code == 403
    assert client.post("/api/visitors/verify", headers=other_admin, json={"credential": visitor_pass["qr_payload"], "event_type": "entry"}).status_code == 403
    entry = client.post("/api/visitors/verify", headers=admin, json={"credential": visitor_pass["qr_payload"], "event_type": "entry"})
    assert entry.status_code == 201 and entry.json()["event_type"] == "entry"
    assert client.post("/api/visitors/verify", headers=admin, json={"credential": visitor_pass["qr_payload"], "event_type": "entry"}).status_code == 409
    exit_event = client.post("/api/visitors/verify", headers=admin, json={"credential": visitor_pass["qr_payload"], "event_type": "exit"})
    assert exit_event.status_code == 201
    assert client.post("/api/visitors/verify", headers=admin, json={"credential": visitor_pass["qr_payload"], "event_type": "entry"}).status_code == 409
    with SessionLocal() as db:
        saved = db.scalar(select(VisitorPass).where(VisitorPass.id == visitor_pass["id"]))
        assert saved.status == "used" and len(saved.events) == 2
        expired = VisitorPass(pass_code="VP-EXPIRED-TEST", token_hash="e" * 64, society_id=society_id,
            flat_id=flat_id, resident_profile_id=saved.resident_profile_id, visitor_name="Expired Guest",
            relationship_label="Friend", purpose="Test", starts_at=utcnow() - timedelta(hours=2),
            expires_at=utcnow() - timedelta(hours=1), status="approved", created_at=utcnow() - timedelta(hours=2))
        db.add(expired); db.commit(); expired_id = expired.id
    expired_payload = "x" * 40
    with SessionLocal() as db:
        row = db.get(VisitorPass, expired_id)
        row.token_hash = __import__("hashlib").sha256(expired_payload.encode()).hexdigest()
        db.commit()
    denied = client.post("/api/visitors/verify", headers=admin, json={"credential": expired_payload, "event_type": "entry"})
    assert denied.status_code == 410
    assert client.get(f"/api/visitors/passes?status_filter=expired", headers=resident).status_code == 200


def test_recurring_authorization_and_walkin_decisions(client):
    society_id, flat_id, admin, resident = complaint_context(client, "visitor-walkin")
    created = client.post("/api/visitors/authorizations", headers=resident, json={
        "flat_id": flat_id, "visitor_name": "Regular Helper", "relationship_label": "Service professional",
        "purpose": "Weekly cleaning", "valid_from": utcnow().isoformat(), "valid_until": (utcnow() + timedelta(days=20)).isoformat(),
    })
    assert created.status_code == 201, created.text
    credential = created.json()["qr_payload"]
    assert "<svg" in created.json()["qr_svg"]
    assert client.post("/api/visitors/verify", headers=admin, json={"credential": credential, "event_type": "entry"}).status_code == 201
    assert client.post("/api/visitors/verify", headers=admin, json={"credential": credential, "event_type": "exit"}).status_code == 201
    assert client.post("/api/visitors/verify", headers=admin, json={"credential": credential, "event_type": "entry"}).status_code == 201
    assert client.post("/api/visitors/verify", headers=admin, json={"credential": credential, "event_type": "entry"}).status_code == 409
    assert client.delete(f"/api/visitors/authorizations/{created.json()['id']}", headers=resident).status_code == 200
    assert client.post("/api/visitors/verify", headers=admin, json={"credential": credential, "event_type": "entry"}).status_code == 410

    profile_id = client.get("/api/residents/me", headers=resident).json()[0]["id"]
    walkin = client.post("/api/visitors/requests", headers=admin, json={"flat_id": flat_id, "resident_profile_id": profile_id,
        "visitor_name": "At Gate", "relationship_label": "Guest", "purpose": "Walk-in"})
    assert walkin.status_code == 201 and walkin.json()["status"] == "pending"
    request_id = walkin.json()["id"]
    assert client.post("/api/visitors/verify", headers=admin, json={"request_id": request_id, "event_type": "entry"}).status_code == 409
    denied = client.patch(f"/api/visitors/requests/{request_id}/decision", headers=resident, json={"decision": "deny", "note": "Not expected"})
    assert denied.status_code == 200 and denied.json()["status"] == "denied" and denied.json()["decision_by_name"]
    assert client.post("/api/visitors/verify", headers=admin, json={"request_id": request_id, "event_type": "entry"}).status_code == 409

    approved_request = client.post("/api/visitors/requests", headers=admin, json={"flat_id": flat_id, "resident_profile_id": profile_id,
        "visitor_name": "Approved Guest", "relationship_label": "Family", "purpose": "Pickup"}).json()
    approved = client.patch(f"/api/visitors/requests/{approved_request['id']}/decision", headers=resident, json={"decision": "approve"})
    assert approved.status_code == 200 and approved.json()["status"] == "approved"
    assert client.post("/api/visitors/verify", headers=admin, json={"request_id": approved_request["id"], "event_type": "entry"}).status_code == 201
    assert client.post("/api/visitors/verify", headers=admin, json={"request_id": approved_request["id"], "event_type": "exit"}).status_code == 201
    events = client.get("/api/visitors/events", headers=resident).json()
    assert any(row["visitor_name"] == "Approved Guest" and row["event_type"] == "entry" for row in events)
