import hashlib
import hmac
import json
import uuid
from unittest.mock import patch

from .conftest import API, internal


def _create(c, amount=50000):
    return c.post(f"{API}/internal/orders", json={"source_service": "market", "source_order_id": str(uuid.uuid4()), "amount_paise": amount, "receipt": "r1", "notes": {}}, headers=internal())


def test_internal_routes_require_token(ctx):
    c, _ = ctx
    assert c.post(f"{API}/internal/orders", json={"source_service": "market", "source_order_id": str(uuid.uuid4()), "amount_paise": 100, "receipt": "r", "notes": {}}).status_code == 403


def test_create_order_mock_mode(ctx):
    c, _ = ctx
    r = _create(c)
    assert r.status_code == 201
    body = r.json()
    assert body["razorpay_order_id"].startswith("order_mock_")
    assert body["amount_paise"] == 50000


def test_verify_wrong_signature_rejected(ctx):
    c, _ = ctx
    order = _create(c).json()
    source_order_id = str(uuid.uuid4())
    # The order was created against a different source_order_id than we verify with: 404, not 400.
    r = c.post(f"{API}/internal/verify", json={"source_order_id": source_order_id, "razorpay_order_id": order["razorpay_order_id"],
                                                "razorpay_payment_id": "pay_123", "razorpay_signature": "wrong"}, headers=internal())
    assert r.status_code == 404


def test_verify_then_idempotent(ctx):
    c, _ = ctx
    source_order_id = str(uuid.uuid4())
    order = c.post(f"{API}/internal/orders", json={"source_service": "market", "source_order_id": source_order_id, "amount_paise": 20000, "receipt": "r2", "notes": {}}, headers=internal()).json()
    sig = f"mock_sig_{order['razorpay_order_id']}_pay_abc"
    r1 = c.post(f"{API}/internal/verify", json={"source_order_id": source_order_id, "razorpay_order_id": order["razorpay_order_id"],
                                                 "razorpay_payment_id": "pay_abc", "razorpay_signature": sig}, headers=internal())
    assert r1.status_code == 200 and r1.json()["ok"] is True and r1.json()["status"] == "captured"
    # Calling verify again (e.g. the webhook also landed) must stay a no-op 200, not re-verify.
    r2 = c.post(f"{API}/internal/verify", json={"source_order_id": source_order_id, "razorpay_order_id": order["razorpay_order_id"],
                                                 "razorpay_payment_id": "pay_abc", "razorpay_signature": "garbage"}, headers=internal())
    assert r2.status_code == 200 and r2.json()["status"] == "captured"


def test_verify_bad_signature_400(ctx):
    c, _ = ctx
    source_order_id = str(uuid.uuid4())
    order = c.post(f"{API}/internal/orders", json={"source_service": "market", "source_order_id": source_order_id, "amount_paise": 20000, "receipt": "r3", "notes": {}}, headers=internal()).json()
    r = c.post(f"{API}/internal/verify", json={"source_order_id": source_order_id, "razorpay_order_id": order["razorpay_order_id"],
                                                "razorpay_payment_id": "pay_abc", "razorpay_signature": "not-it"}, headers=internal())
    assert r.status_code == 400


def _paid_order(c, amount=30000):
    source_order_id = str(uuid.uuid4())
    order = c.post(f"{API}/internal/orders", json={"source_service": "market", "source_order_id": source_order_id, "amount_paise": amount, "receipt": "rp", "notes": {}}, headers=internal()).json()
    sig = f"mock_sig_{order['razorpay_order_id']}_pay_xyz"
    with patch("app.core.market_client.mark_order_paid"):
        c.post(f"{API}/internal/verify", json={"source_order_id": source_order_id, "razorpay_order_id": order["razorpay_order_id"],
                                                "razorpay_payment_id": "pay_xyz", "razorpay_signature": sig}, headers=internal())
    return source_order_id, amount


def test_full_refund(ctx):
    c, _ = ctx
    source_order_id, amount = _paid_order(c)
    r = c.post(f"{API}/internal/refunds", json={"source_order_id": source_order_id, "reason": "Customer cancelled", "created_by": "+919999999999"}, headers=internal())
    assert r.status_code == 200
    body = r.json()
    assert body["amount_paise"] == amount and body["payment_status"] == "refunded"


def test_partial_then_overrefund_rejected(ctx):
    c, _ = ctx
    source_order_id, amount = _paid_order(c)
    r1 = c.post(f"{API}/internal/refunds", json={"source_order_id": source_order_id, "amount_paise": amount // 2, "reason": "Partial goodwill", "created_by": "+919999999999"}, headers=internal())
    assert r1.status_code == 200 and r1.json()["payment_status"] == "partially_refunded"
    r2 = c.post(f"{API}/internal/refunds", json={"source_order_id": source_order_id, "amount_paise": amount, "reason": "Too much", "created_by": "+919999999999"}, headers=internal())
    assert r2.status_code == 422


def test_webhook_bad_signature_rejected(ctx):
    c, _ = ctx
    r = c.post(f"{API}/webhooks/razorpay", content=json.dumps({"event": "payment.failed", "payload": {}}).encode(), headers={"X-Razorpay-Signature": "nope"})
    assert r.status_code == 400


def _signed(body: dict) -> tuple[bytes, str]:
    raw = json.dumps(body).encode()
    return raw, hmac.new(b"test-webhook-secret", raw, hashlib.sha256).hexdigest()


def test_webhook_payment_captured_is_idempotent(ctx):
    c, _ = ctx
    source_order_id, amount = str(uuid.uuid4()), 15000
    order = c.post(f"{API}/internal/orders", json={"source_service": "market", "source_order_id": source_order_id, "amount_paise": amount, "receipt": "r4", "notes": {}}, headers=internal()).json()
    body = {"event": "payment.captured", "payload": {"payment": {"entity": {"id": "pay_webhook_1", "order_id": order["razorpay_order_id"], "method": "upi"}}}}
    raw, sig = _signed(body)
    with patch("app.api.v1.webhooks.mark_order_paid") as mop:
        r1 = c.post(f"{API}/webhooks/razorpay", content=raw, headers={"X-Razorpay-Signature": sig, "Content-Type": "application/json"})
        assert r1.status_code == 200 and mop.called
        mop.reset_mock()
        r2 = c.post(f"{API}/webhooks/razorpay", content=raw, headers={"X-Razorpay-Signature": sig, "Content-Type": "application/json"})
        assert r2.status_code == 200 and r2.json().get("duplicate") is True and not mop.called
