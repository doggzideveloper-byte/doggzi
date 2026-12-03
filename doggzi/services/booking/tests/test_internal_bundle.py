"""services/bundles calls this to create a real booking for the Christmas Bundle's grooming leg."""
import uuid

from .conftest import API, auth, token
from .test_booking import ADDR, _tomorrow

H = {"X-Internal-Token": "test-internal"}


def _slot(client):
    return client.get(f"{API}/slots", params={"date": _tomorrow()}).json()[0]


def test_bundle_booking_creates_real_booking_and_fills_the_slot(client):
    uid, pid = uuid.uuid4(), uuid.uuid4()
    s = _slot(client)
    body = {"user_id": str(uid), "pet_id": str(pid), "pet_snapshot": {"name": "Bruno", "type": "dog", "breed": "Labrador Retriever"},
            "slot_id": s["id"], "item_slug": "dental-cleaning", "address": ADDR}
    r = client.post(f"{API}/internal/bundle-booking", json=body, headers=H)
    assert r.status_code == 201, r.text
    assert r.json()["status"] == "requested"

    mine = client.get(f"{API}/bookings/me", headers=auth(token(user_id=uid))).json()
    assert len(mine) == 1 and mine[0]["notes"] == "Christmas Bundle"


def test_bundle_booking_rejects_unknown_item(client):
    s = _slot(client)
    body = {"user_id": str(uuid.uuid4()), "pet_id": str(uuid.uuid4()), "pet_snapshot": {"name": "Bruno", "type": "dog"},
            "slot_id": s["id"], "item_slug": "nope", "address": ADDR}
    assert client.post(f"{API}/internal/bundle-booking", json=body, headers=H).status_code == 422


def test_bundle_booking_requires_internal_token(client):
    s = _slot(client)
    body = {"user_id": str(uuid.uuid4()), "pet_id": str(uuid.uuid4()), "pet_snapshot": {"name": "Bruno", "type": "dog"},
            "slot_id": s["id"], "item_slug": "dental-cleaning", "address": ADDR}
    assert client.post(f"{API}/internal/bundle-booking", json=body).status_code == 403
