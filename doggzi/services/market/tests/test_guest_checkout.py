import uuid
from datetime import datetime, timedelta, timezone

import jwt

from app.models import Order

from .conftest import API, auth

ADDR = {"line1": "Flat 12B", "line2": "Sector 56", "city": "Gurgaon", "pincode": "122011"}


def guest_token(phone: str = "+919876543210", name: str = "Priya Sharma", guest_id: uuid.UUID | None = None) -> str:
    now = datetime.now(timezone.utc)
    gid = str(guest_id or uuid.uuid4())
    return jwt.encode({"typ": "guest", "guest_id": gid, "phone": phone, "name": name, "iat": now, "exp": now + timedelta(hours=3)}, "test-auth-secret", algorithm="HS256")


def _items(c):
    return c.get(f"{API}/catalog", params={"pet_type": "dog"}).json()["items"]


def test_guest_can_checkout_without_otp_and_order_starts_unverified(ctx):
    c, S = ctx
    h = {**auth(guest_token()), "X-Cart-Id": str(uuid.uuid4())}
    a = _items(c)[0]
    r = c.post(f"{API}/orders", json={"address": ADDR, "lines": [{"listing_id": a["id"], "qty": 1}], "customer_name": "Priya Sharma"}, headers=h)
    assert r.status_code == 201, r.text
    order = r.json()["order"]
    assert order["is_guest"] is True and order["phone_verified"] is False
    with S() as s:
        row = s.get(Order, uuid.UUID(order["id"]))
        assert row.customer_phone == "+919876543210" and row.customer_name == "Priya Sharma" and row.is_guest is True


def test_guest_checkout_requires_a_name(ctx):
    c, _ = ctx
    h = {**auth(guest_token()), "X-Cart-Id": str(uuid.uuid4())}
    a = _items(c)[0]
    r = c.post(f"{API}/orders", json={"address": ADDR, "lines": [{"listing_id": a["id"], "qty": 1}]}, headers=h)
    assert r.status_code == 422


def test_phone_change_before_paying_is_just_a_new_guest_token(ctx):
    """"Change number" in the UI = a fresh /guest call = a new token. Nothing to migrate: the order
    doesn't exist yet, so whichever token is current when the order is created is what sticks."""
    c, _ = ctx
    a = _items(c)[0]
    first = guest_token(phone="+919876500000")
    second = guest_token(phone="+919876511111")
    r = c.post(f"{API}/orders", json={"address": ADDR, "lines": [{"listing_id": a["id"], "qty": 1}], "customer_name": "Priya"},
               headers={**auth(second), "X-Cart-Id": str(uuid.uuid4())})
    assert r.status_code == 201
    assert r.json()["order"]["is_guest"] is True
    # the order was created under the SECOND number, never the first
    assert c.get(f"{API}/orders/{r.json()['order']['id']}", headers=auth(first)).status_code == 404


def test_phone_verified_only_after_payment_is_captured(ctx):
    c, _ = ctx
    h = {**auth(guest_token()), "X-Cart-Id": str(uuid.uuid4())}
    a = _items(c)[0]
    o = c.post(f"{API}/orders", json={"address": ADDR, "lines": [{"listing_id": a["id"], "qty": 1}], "customer_name": "Priya"}, headers=h).json()["order"]
    assert o["phone_verified"] is False
    # a failed/abandoned checkout (never paid) stays unverified
    assert c.get(f"{API}/orders/{o['id']}", headers=h).json()["phone_verified"] is False
    paid = c.post(f"{API}/orders/{o['id']}/pay/mock", headers=h).json()
    assert paid["status"] == "paid" and paid["phone_verified"] is True


def test_logged_in_orders_are_verified_immediately_not_guest(ctx):
    from .conftest import token

    c, _ = ctx
    h = {**auth(token()), "X-Cart-Id": str(uuid.uuid4())}
    a = _items(c)[0]
    o = c.post(f"{API}/orders", json={"address": ADDR, "lines": [{"listing_id": a["id"], "qty": 1}]}, headers=h).json()["order"]
    assert o["is_guest"] is False and o["phone_verified"] is True


def test_admin_sub_order_dict_exposes_guest_and_verified_flags(ctx):
    c, _ = ctx
    h = {**auth(guest_token()), "X-Cart-Id": str(uuid.uuid4())}
    a = _items(c)[0]
    o = c.post(f"{API}/orders", json={"address": ADDR, "lines": [{"listing_id": a["id"], "qty": 1}], "customer_name": "Priya"}, headers=h).json()["order"]
    c.post(f"{API}/orders/{o['id']}/pay/mock", headers=h)
    rows = c.get(f"{API}/internal/admin/sub-orders", headers={"X-Internal-Token": "test-internal"}).json()
    row = next(r for r in rows if r["order_id"] == o["id"])
    assert row["is_guest"] is True and row["phone_verified"] is True


def test_link_guest_orders_repoints_user_id_on_real_login(ctx):
    c, S = ctx
    phone = "+919876522222"
    h = {**auth(guest_token(phone=phone)), "X-Cart-Id": str(uuid.uuid4())}
    a = _items(c)[0]
    o = c.post(f"{API}/orders", json={"address": ADDR, "lines": [{"listing_id": a["id"], "qty": 1}], "customer_name": "Priya"}, headers=h).json()["order"]

    real_user_id = uuid.uuid4()
    r = c.post(f"{API}/internal/auth/link-guest", json={"phone": phone, "user_id": str(real_user_id)}, headers={"X-Internal-Token": "test-internal"})
    assert r.status_code == 200 and r.json()["linked"] == 1
    with S() as s:
        row = s.get(Order, uuid.UUID(o["id"]))
        assert str(row.user_id) == str(real_user_id) and row.is_guest is False
        assert row.phone_verified is False  # linking doesn't retroactively verify an unpaid order


def test_link_guest_internal_endpoint_requires_token(ctx):
    c, _ = ctx
    assert c.post(f"{API}/internal/auth/link-guest", json={"phone": "+919876500000", "user_id": str(uuid.uuid4())}).status_code == 403


def test_unpaid_order_is_invisible_on_the_main_board_but_listed_as_pending(ctx):
    c, _ = ctx
    h = {**auth(guest_token(phone="+919876544444")), "X-Cart-Id": str(uuid.uuid4())}
    a = _items(c)[0]
    o = c.post(f"{API}/orders", json={"address": ADDR, "lines": [{"listing_id": a["id"], "qty": 1}], "customer_name": "Priya"}, headers=h).json()["order"]
    rows = c.get(f"{API}/internal/admin/sub-orders", headers={"X-Internal-Token": "test-internal"}).json()
    assert not any(r["order_id"] == o["id"] for r in rows)  # no sub-order exists yet: nothing to show
    pending = c.get(f"{API}/internal/admin/orders/pending", headers={"X-Internal-Token": "test-internal"}).json()
    row = next(r for r in pending if r["id"] == o["id"])
    assert row["customer_phone"] == "+919876544444" and row["status"] == "pending_payment" and row["source"] == "marketplace"
    # once paid, it drops off the pending list
    c.post(f"{API}/orders/{o['id']}/pay/mock", headers=h)
    pending2 = c.get(f"{API}/internal/admin/orders/pending", headers={"X-Internal-Token": "test-internal"}).json()
    assert not any(r["id"] == o["id"] for r in pending2)


def test_captured_payment_reports_the_lead_as_paid(ctx, monkeypatch):
    from app.api.v1 import orders as orders_module

    calls = []
    monkeypatch.setattr(orders_module.auth_client, "mark_lead_paid", lambda phone, order_ref: calls.append((phone, order_ref)))
    c, _ = ctx
    h = {**auth(guest_token(phone="+919876533333")), "X-Cart-Id": str(uuid.uuid4())}
    a = _items(c)[0]
    o = c.post(f"{API}/orders", json={"address": ADDR, "lines": [{"listing_id": a["id"], "qty": 1}], "customer_name": "Priya"}, headers=h).json()["order"]
    c.post(f"{API}/orders/{o['id']}/pay/mock", headers=h)
    assert calls == [("+919876533333", f"market:{o['id']}")]
