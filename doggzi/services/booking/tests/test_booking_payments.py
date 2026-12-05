"""Grooming/spa/training bookings are confirmed only once Razorpay captures the payment (same rule
as Marketplace). Boarding/pickup never reach create_booking at all -- covered by test_booking.py's
existing "Boarding and pickup are arranged on WhatsApp" check."""
import uuid
from datetime import timedelta

from app.core.time import utcnow
from app.models import Booking

from .conftest import API, SESSION, auth, token
from .test_booking import ADDR, _me, _slot


def test_booking_not_confirmed_or_dispatched_before_capture(client):
    h, pet = _me()
    s = _slot(client)
    created = client.post(f"{API}/bookings", json={"pet_id": pet, "slot_id": s["id"], "item_slugs": ["dental-cleaning"], "address": ADDR}, headers=h).json()
    b = created["booking"]
    assert b["status"] == "payment_pending"
    assert created["payment"]["mode"] == "mock"
    # not sent to a provider: no start/end codes assigned yet
    assert client.get(f"{API}/bookings/{b['id']}/codes", headers=h).json()["start"] is None


def test_server_recomputes_price_ignoring_client_total(client):
    h, pet = _me()
    s = _slot(client, i=1)
    item = next(i for i in client.get(f"{API}/catalog", params={"pet_type": "dog"}).json()["items"] if i["slug"] == "dental-cleaning")
    created = client.post(f"{API}/bookings", json={"pet_id": pet, "slot_id": s["id"], "item_slugs": ["dental-cleaning"], "address": ADDR, "client_total_paise": 1}, headers=h).json()
    assert created["booking"]["total_paise"] == item["price_paise"]
    assert created["payment"]["amount_paise"] == item["price_paise"]


def test_cancelled_or_expired_payment_stays_unconfirmed(client):
    h, pet = _me()
    s = _slot(client, i=2)
    created = client.post(f"{API}/bookings", json={"pet_id": pet, "slot_id": s["id"], "item_slugs": ["dental-cleaning"], "address": ADDR}, headers=h).json()["booking"]
    bid = uuid.UUID(created["id"])

    # abandoned past the hold window: pay/mock expires it rather than confirming
    with SESSION["S"]() as db:
        row = db.get(Booking, bid)
        row.expires_at = utcnow() - timedelta(minutes=1)
        db.commit()
    r = client.post(f"{API}/bookings/{created['id']}/pay/mock", headers=h)
    assert r.status_code == 409
    with SESSION["S"]() as db:
        assert db.get(Booking, bid).status == "expired"
    # the slot was freed
    assert next(x for x in client.get(f"{API}/slots", params={"date": s["starts_at"][:10]}).json() if x["id"] == s["id"])["available"] is True


def test_admin_cannot_confirm_an_unpaid_booking(client):
    h, pet = _me()
    s = _slot(client, i=3)
    created = client.post(f"{API}/bookings", json={"pet_id": pet, "slot_id": s["id"], "item_slugs": ["dental-cleaning"], "address": ADDR}, headers=h).json()["booking"]
    a = auth(token("ADMIN"))
    assert client.patch(f"{API}/admin/bookings/{created['id']}/status", json={"status": "confirmed"}, headers=a).status_code == 409
    assert client.patch(f"{API}/admin/bookings/{created['id']}/status", json={"status": "cancelled"}, headers=a).status_code == 200


def test_unpaid_booking_is_off_the_main_board_but_listed_as_pending(client):
    h, pet = _me()
    s = _slot(client, i=6)
    created = client.post(f"{API}/bookings", json={"pet_id": pet, "slot_id": s["id"], "item_slugs": ["dental-cleaning"], "address": ADDR}, headers=h).json()["booking"]
    board = client.get(f"{API}/internal/admin/bookings", headers={"X-Internal-Token": "test-internal"}).json()
    assert not any(b["id"] == created["id"] for b in board)
    pending = client.get(f"{API}/internal/admin/bookings/pending", headers={"X-Internal-Token": "test-internal"}).json()
    row = next(b for b in pending if b["id"] == created["id"])
    assert row["status"] == "payment_pending" and row["source"] == "services"
    client.post(f"{API}/bookings/{created['id']}/pay/mock", headers=h)
    pending2 = client.get(f"{API}/internal/admin/bookings/pending", headers={"X-Internal-Token": "test-internal"}).json()
    assert not any(b["id"] == created["id"] for b in pending2)


def test_captured_payment_reports_the_lead_as_paid(client, monkeypatch):
    from app.api.v1 import public as public_module

    calls = []
    monkeypatch.setattr(public_module.auth_client, "mark_lead_paid", lambda phone, order_ref: calls.append((phone, order_ref)))
    h, pet = _me()
    s = _slot(client, i=5)
    created = client.post(f"{API}/bookings", json={"pet_id": pet, "slot_id": s["id"], "item_slugs": ["dental-cleaning"], "address": ADDR}, headers=h).json()["booking"]
    client.post(f"{API}/bookings/{created['id']}/pay/mock", headers=h)
    assert calls == [("+919876543210", f"booking:{created['id']}")]


def test_admin_refund_requires_a_paid_booking(client):
    h, pet = _me()
    s = _slot(client, i=4)
    created = client.post(f"{API}/bookings", json={"pet_id": pet, "slot_id": s["id"], "item_slugs": ["dental-cleaning"], "address": ADDR}, headers=h).json()["booking"]
    r = client.post(f"{API}/internal/admin/bookings/{created['id']}/refund", headers={"X-Internal-Token": "test-internal"})
    assert r.status_code == 409

    paid = client.post(f"{API}/bookings/{created['id']}/pay/mock", headers=h).json()
    r2 = client.post(f"{API}/internal/admin/bookings/{paid['id']}/refund", json={"reason": "Customer no-show"}, headers={"X-Internal-Token": "test-internal"})
    assert r2.status_code == 200, r2.text
    body = r2.json()
    assert body["refund_status"] == "refunded" and body["refunded_paise"] == paid["total_paise"]
    assert client.post(f"{API}/internal/admin/bookings/{paid['id']}/refund", headers={"X-Internal-Token": "test-internal"}).status_code == 409
