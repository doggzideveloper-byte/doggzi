"""Payment Links (ADMIN only): create, list, cancel, reconcile. Every write is audited."""
from app.models import AuditEntry
from tests.conftest import API, console


def audit(S):
    with S() as db:
        return db.query(AuditEntry).order_by(AuditEntry.created_at).all()


def test_list_payment_links(ctx):
    c, _, up = ctx
    r = c.get(f"{API}/payment-links", headers=console())
    assert r.status_code == 200
    assert r.json()[0]["razorpay_payment_link_id"] == up.payment_link["razorpay_payment_link_id"]


def test_create_payment_link_forwards_amount_and_reason_and_is_audited(ctx):
    c, S, up = ctx
    body = {"amount_paise": 50000, "bill_note": "Grooming top-up", "customer_name": "Priya", "customer_phone": "9876543210"}
    r = c.post(f"{API}/payment-links", json=body, headers=console())
    assert r.status_code == 201
    method, svc, path, sent, _ = up.calls[-1]
    assert (method, svc, path) == ("POST", "payments", "/payment-links")
    assert sent["amount_paise"] == 50000 and sent["customer_name"] == "Priya" and sent["created_by"] == "+91 90000 00003"
    rows = audit(S)
    assert rows[-1].module == "Payments" and "Priya" in rows[-1].action


def test_cancel_payment_link_is_audited(ctx):
    c, S, up = ctx
    link_id = up.payment_link["id"]
    r = c.post(f"{API}/payment-links/{link_id}/cancel", headers=console())
    assert r.status_code == 200 and r.json()["status"] == "cancelled"
    method, svc, path, _, _ = up.calls[-1]
    assert (method, svc, path) == ("POST", "payments", f"/payment-links/{link_id}/cancel")
    rows = audit(S)
    assert rows[-1].after == "cancelled"


def test_reconcile_payment_link_tags_an_order(ctx):
    c, S, up = ctx
    link_id = up.payment_link["id"]
    order_id = "00000000-0000-0000-0000-0000000000f1"
    r = c.patch(f"{API}/payment-links/{link_id}/link", json={"linked_order_id": order_id}, headers=console())
    assert r.status_code == 200 and r.json()["linked_order_id"] == order_id
    method, svc, path, sent, _ = up.calls[-1]
    assert (method, svc, path) == ("PATCH", "payments", f"/payment-links/{link_id}/link") and sent["linked_order_id"] == order_id


def test_ops_cannot_touch_payment_links(ctx):
    c, _, _ = ctx
    ops = console(("OPS",))
    assert c.get(f"{API}/payment-links", headers=ops).status_code == 403
    assert c.post(f"{API}/payment-links", json={"amount_paise": 100}, headers=ops).status_code == 403
