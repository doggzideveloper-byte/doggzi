"""services/bundles calls this to create a real order for the Christmas Bundle's accessory leg."""
import uuid

from sqlalchemy import select

from app.models import Listing, Order, SubOrder

from .conftest import API, auth, token

A = f"{API}/internal"
H = {"X-Internal-Token": "test-internal"}
ADDR = {"line1": "Flat 12B", "line2": "Sector 56", "city": "Gurgaon", "pincode": "122011"}


def test_bundle_order_creates_real_paid_order_and_sub_order(ctx):
    c, S = ctx
    with S() as s:
        lid = s.scalars(select(Listing).where(Listing.stock_qty > 2)).first().id
    uid = uuid.uuid4()
    r = c.post(f"{A}/bundle-order", json={"user_id": str(uid), "listing_id": str(lid), "address": ADDR, "pet": {"name": "Bruno", "type": "dog"}}, headers=H)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["status"] == "paid"

    orders = c.get(f"{API}/orders/me", headers=auth(token(user_id=uid))).json()
    assert len(orders) == 1 and orders[0]["id"] == body["order_id"] and len(orders[0]["sub_orders"]) == 1
    with S() as s:
        assert s.get(SubOrder, uuid.UUID(body["sub_order_id"])).status == "placed"


def test_bundle_order_requires_internal_token(ctx):
    c, S = ctx
    with S() as s:
        lid = s.scalars(select(Listing)).first().id
    assert c.post(f"{A}/bundle-order", json={"user_id": str(uuid.uuid4()), "listing_id": str(lid), "address": ADDR}).status_code == 403
