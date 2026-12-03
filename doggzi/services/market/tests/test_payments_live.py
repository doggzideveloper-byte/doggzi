import uuid

import pytest

from app.core.config import get_settings
from app.models import Order

from .conftest import API, auth, token

ADDR = {"line1": "Flat 12B", "line2": "Sector 56", "city": "Gurgaon", "pincode": "122011"}


@pytest.fixture()
def razorpay_mode():
    s = get_settings()
    before = s.payments_mode
    s.payments_mode = "razorpay"
    yield s
    s.payments_mode = before


def _items(c):
    return c.get(f"{API}/catalog", params={"pet_type": "dog"}).json()["items"]


def test_create_order_calls_payments_service(ctx, razorpay_mode, monkeypatch):
    c, S = ctx
    monkeypatch.setattr("app.core.payments_client.create_order", lambda source_order_id, amount_paise, receipt: {"razorpay_order_id": "order_test_1", "key_id": "rzp_test_key"})
    h = {**auth(token()), "X-Cart-Id": str(uuid.uuid4())}
    a = _items(c)[0]
    r = c.post(f"{API}/orders", json={"address": ADDR, "lines": [{"listing_id": a["id"], "qty": 1}]}, headers=h)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["payment"] == {"mode": "razorpay", "amount_paise": body["payment"]["amount_paise"], "currency": "INR", "razorpay_order_id": "order_test_1", "razorpay_key_id": "rzp_test_key"}
    with S() as s:
        o = s.get(Order, uuid.UUID(body["order"]["id"]))
        assert o.razorpay_order_id == "order_test_1"


def test_pay_verify_rejects_amount_mismatch(ctx, razorpay_mode, monkeypatch):
    c, _ = ctx
    monkeypatch.setattr("app.core.payments_client.create_order", lambda source_order_id, amount_paise, receipt: {"razorpay_order_id": "order_test_2", "key_id": "k"})
    h = {**auth(token()), "X-Cart-Id": str(uuid.uuid4())}
    a = _items(c)[0]
    order = c.post(f"{API}/orders", json={"address": ADDR, "lines": [{"listing_id": a["id"], "qty": 1}]}, headers=h).json()["order"]
    monkeypatch.setattr("app.core.payments_client.verify", lambda *a, **k: {"ok": True, "status": "captured", "amount_paise": 1})
    r = c.post(f"{API}/orders/{order['id']}/pay/verify", json={"razorpay_payment_id": "pay_1", "razorpay_signature": "sig"}, headers=h)
    assert r.status_code == 400


def test_pay_verify_success_finalizes_order(ctx, razorpay_mode, monkeypatch):
    c, _ = ctx
    monkeypatch.setattr("app.core.payments_client.create_order", lambda source_order_id, amount_paise, receipt: {"razorpay_order_id": "order_test_3", "key_id": "k"})
    h = {**auth(token()), "X-Cart-Id": str(uuid.uuid4())}
    a = _items(c)[0]
    order = c.post(f"{API}/orders", json={"address": ADDR, "lines": [{"listing_id": a["id"], "qty": 1}]}, headers=h).json()["order"]
    monkeypatch.setattr("app.core.payments_client.verify", lambda *a, **k: {"ok": True, "status": "captured", "amount_paise": order["total_paise"]})
    r = c.post(f"{API}/orders/{order['id']}/pay/verify", json={"razorpay_payment_id": "pay_1", "razorpay_signature": "sig"}, headers=h)
    assert r.status_code == 200 and r.json()["status"] == "paid"


def test_sub_order_refund_calls_payments_service_in_razorpay_mode(ctx, razorpay_mode, monkeypatch):
    c, _ = ctx
    monkeypatch.setattr("app.core.payments_client.create_order", lambda source_order_id, amount_paise, receipt: {"razorpay_order_id": "order_test_4", "key_id": "k"})
    h = {**auth(token()), "X-Cart-Id": str(uuid.uuid4())}
    a = _items(c)[0]
    order = c.post(f"{API}/orders", json={"address": ADDR, "lines": [{"listing_id": a["id"], "qty": 1}]}, headers=h).json()["order"]
    monkeypatch.setattr("app.core.payments_client.verify", lambda *a, **k: {"ok": True, "status": "captured", "amount_paise": order["total_paise"]})
    c.post(f"{API}/orders/{order['id']}/pay/verify", json={"razorpay_payment_id": "pay_1", "razorpay_signature": "sig"}, headers=h)
    sid = c.get(f"{API}/orders/{order['id']}", headers=h).json()["sub_orders"][0]["id"]

    calls = []
    monkeypatch.setattr("app.core.payments_client.refund", lambda order_id, amount_paise, reason, created_by: calls.append((order_id, amount_paise, reason, created_by)) or {"razorpay_refund_id": "rfnd_1", "amount_paise": amount_paise, "status": "processed", "payment_status": "refunded"})
    H = {"X-Internal-Token": "test-internal"}
    r = c.post(f"{API}/internal/admin/sub-orders/{sid}/refund", json={"reason": "Customer changed mind", "created_by": "+919999999999"}, headers=H)
    assert r.status_code == 200
    body = r.json()
    assert body["refund_status"] == "refunded" and body["refund_reason"] == "Customer changed mind" and len(calls) == 1
