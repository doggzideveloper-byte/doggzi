"""services/bundles: one checkout, three linked legs. The coupons/booking/market services
themselves are mocked here — their own behaviour is covered by their own test suites."""
import uuid
from datetime import timedelta
from unittest.mock import patch

from app.core.booking_client import BookingFailed
from app.core.market_client import MarketOrderFailed
from app.core.time import utcnow
from app.models import Bundle, BundleItem

from .conftest import API, auth, token

ADDR = {"line1": "Flat 12B", "line2": "Sector 56", "city": "Gurgaon", "pincode": "122011"}


def _make_bundle(S, *, daily_cap=None, two_accessories=False, price_paise=55900):
    with S() as s:
        b = Bundle(name="Christmas Bundle", price_paise=price_paise, start_at=utcnow() - timedelta(days=1), end_at=utcnow() + timedelta(days=10), daily_cap=daily_cap, active=True)
        s.add(b)
        s.flush()
        s.add(BundleItem(bundle_id=b.id, vertical="fresh_food", label="2 x Fresh Food, 600g", qty=2, value_paise=20000, sort_order=0))
        s.add(BundleItem(bundle_id=b.id, vertical="grooming", ref="dental-cleaning", label="Grooming session", qty=1, value_paise=30000, sort_order=1))
        if two_accessories:
            s.add(BundleItem(bundle_id=b.id, vertical="accessory", ref=str(uuid.uuid4()), label="Collar", qty=1, value_paise=15000, sort_order=2))
            s.add(BundleItem(bundle_id=b.id, vertical="accessory", ref=str(uuid.uuid4()), label="Leash", qty=1, value_paise=15000, sort_order=3))
        else:
            s.add(BundleItem(bundle_id=b.id, vertical="accessory", ref=str(uuid.uuid4()), label="Collar", qty=1, value_paise=15000, sort_order=2))
        s.commit()
        return b.id


def _order_body(accessory_id=None):
    return {
        "pet_id": str(uuid.uuid4()), "pet_snapshot": {"name": "Bruno", "type": "dog", "breed": "Labrador Retriever"},
        "address": ADDR, "grooming_slot_id": str(uuid.uuid4()), "accessory_bundle_item_id": accessory_id,
    }


def test_active_is_null_then_present(ctx):
    c, S = ctx
    assert c.get(f"{API}/active").json() is None
    _make_bundle(S)
    out = c.get(f"{API}/active").json()
    assert out["name"] == "Christmas Bundle" and out["price_paise"] == 55900 and out["value_paise"] == 65000 and len(out["items"]) == 3


def test_happy_path_creates_all_three_legs(ctx):
    c, S = ctx
    _make_bundle(S)
    h = auth(token())
    with patch("app.api.v1.public.create_booking") as cb, patch("app.api.v1.public.create_market_order") as cm:
        cb.return_value = uuid.uuid4()
        cm.return_value = (uuid.uuid4(), uuid.uuid4())
        created = c.post(f"{API}/orders", json=_order_body(), headers=h)
        assert created.status_code == 201, created.text
        oid = created.json()["id"]
        paid = c.post(f"{API}/orders/{oid}/pay/mock", headers=h)
    assert paid.status_code == 200
    body = paid.json()
    assert body["status"] == "paid"
    by_vertical = {s["vertical"]: s for s in body["sub_orders"]}
    assert by_vertical["fresh_food"]["status"] == "pending_dispatch"
    assert by_vertical["grooming"]["status"] == "created"
    assert by_vertical["accessory"]["status"] == "created"
    cb.assert_called_once()
    cm.assert_called_once()


def test_coupon_failure_blocks_order_creation(ctx):
    c, S = ctx
    _make_bundle(S)
    h = auth(token())
    with patch("app.api.v1.public.coupons_client.redeem") as redeem:
        from fastapi import HTTPException
        redeem.side_effect = HTTPException(422, "This code has expired")
        r = c.post(f"{API}/orders", json={**_order_body(), "coupon_code": "OLD10"}, headers=h)
    assert r.status_code == 422 and r.json()["detail"] == "This code has expired"
    assert c.get(f"{API}/orders/me", headers=h).json() == []


def test_valid_coupon_reduces_total(ctx):
    c, S = ctx
    _make_bundle(S)
    h = auth(token())
    with patch("app.api.v1.public.coupons_client.redeem") as redeem:
        redeem.return_value = 5000
        r = c.post(f"{API}/orders", json={**_order_body(), "coupon_code": "welcome50"}, headers=h)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["discount_paise"] == 5000 and body["coupon_code"] == "WELCOME50" and body["total_paise"] == 55900 - 5000


def test_daily_cap_blocks_second_order(ctx):
    c, S = ctx
    _make_bundle(S, daily_cap=1)
    with patch("app.api.v1.public.create_booking"), patch("app.api.v1.public.create_market_order"):
        r1 = c.post(f"{API}/orders", json=_order_body(), headers=auth(token()))
        assert r1.status_code == 201
        r2 = c.post(f"{API}/orders", json=_order_body(), headers=auth(token()))
    assert r2.status_code == 409


def test_failed_grooming_leg_does_not_block_payment_or_other_legs(ctx):
    c, S = ctx
    _make_bundle(S)
    h = auth(token())
    with patch("app.api.v1.public.create_booking") as cb, patch("app.api.v1.public.create_market_order") as cm:
        cb.side_effect = BookingFailed("that slot just filled up")
        cm.return_value = (uuid.uuid4(), uuid.uuid4())
        oid = c.post(f"{API}/orders", json=_order_body(), headers=h).json()["id"]
        paid = c.post(f"{API}/orders/{oid}/pay/mock", headers=h)
    assert paid.status_code == 200
    body = paid.json()
    assert body["status"] == "paid"
    by_vertical = {s["vertical"]: s for s in body["sub_orders"]}
    assert by_vertical["grooming"]["status"] == "failed" and "slot just filled up" in by_vertical["grooming"]["note"]
    assert by_vertical["accessory"]["status"] == "created"


def test_accessory_choice_required_when_bundle_has_more_than_one(ctx):
    c, S = ctx
    _make_bundle(S, two_accessories=True)
    h = auth(token())
    r = c.post(f"{API}/orders", json=_order_body(), headers=h)
    assert r.status_code == 422

    with S() as s:
        bundle = s.query(Bundle).first()
        accessory_id = str(next(i.id for i in bundle.items if i.vertical == "accessory"))
    with patch("app.api.v1.public.create_booking"), patch("app.api.v1.public.create_market_order"):
        r2 = c.post(f"{API}/orders", json=_order_body(accessory_id=accessory_id), headers=h)
    assert r2.status_code == 201


def test_admin_rejects_illegal_status_for_vertical(ctx):
    c, S = ctx
    _make_bundle(S)
    H = {"X-Internal-Token": "test-internal"}
    h = auth(token())
    with patch("app.api.v1.public.create_booking") as cb, patch("app.api.v1.public.create_market_order") as cm:
        cb.return_value = uuid.uuid4()
        cm.return_value = (uuid.uuid4(), uuid.uuid4())
        oid = c.post(f"{API}/orders", json=_order_body(), headers=h).json()["id"]
        c.post(f"{API}/orders/{oid}/pay/mock", headers=h)

    orders = c.get(f"{API}/internal/admin/orders", headers=H).json()
    sub_id = next(s["id"] for o in orders if o["id"] == oid for s in o["sub_orders"] if s["vertical"] == "fresh_food")
    r = c.patch(f"{API}/internal/admin/sub-orders/{sub_id}", json={"status": "created"}, headers=H)
    assert r.status_code == 422
    r2 = c.patch(f"{API}/internal/admin/sub-orders/{sub_id}", json={"status": "sent_to_kitchen"}, headers=H)
    assert r2.status_code == 200
