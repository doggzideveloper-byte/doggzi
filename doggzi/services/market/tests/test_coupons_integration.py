"""Order creation applies a coupon's discount server-side, via a call to the coupons service.
The coupons service itself is mocked here — its own behaviour is covered by services/coupons/tests."""
import uuid
from unittest.mock import patch

from sqlalchemy import select

from app.models import Listing, Order

from .conftest import API, auth, token

ADDR = {"line1": "Flat 12B", "line2": "Sector 56", "city": "Gurgaon", "pincode": "122011"}


def _listing_and_price(S):
    with S() as s:
        lid = s.scalars(select(Listing).where(Listing.stock_qty > 2)).first()
        return lid.id, lid.price_paise + lid.vendor.delivery_fee_paise


def test_valid_coupon_reduces_total_and_is_recorded(ctx):
    c, S = ctx
    lid, price = _listing_and_price(S)
    h = auth(token())
    with patch("app.core.coupons.httpx.post") as post:
        post.return_value.status_code = 200
        post.return_value.json.return_value = {"discount_paise": 5000, "coupon_id": "11111111-1111-1111-1111-111111111111"}
        r = c.post(f"{API}/orders", json={"address": ADDR, "lines": [{"listing_id": str(lid), "qty": 1}], "coupon_code": "welcome50"}, headers=h)
    assert r.status_code == 201, r.text
    body = r.json()["order"]
    assert body["discount_paise"] == 5000 and body["coupon_code"] == "WELCOME50" and body["total_paise"] == price - 5000
    call_kwargs = post.call_args.kwargs
    assert call_kwargs["json"]["code"] == "WELCOME50" and call_kwargs["json"]["scope"] == "marketplace" and call_kwargs["json"]["subtotal_paise"] == price
    assert call_kwargs["json"]["order_ref"] == f"market:{body['id']}"
    with S() as s:
        assert s.get(Order, uuid.UUID(body["id"])).discount_paise == 5000


def test_invalid_coupon_blocks_order_creation(ctx):
    c, S = ctx
    lid, _ = _listing_and_price(S)
    h = auth(token())
    with patch("app.core.coupons.httpx.post") as post:
        post.return_value.status_code = 422
        post.return_value.json.return_value = {"detail": {"reason": "expired", "message": "This code has expired"}}
        r = c.post(f"{API}/orders", json={"address": ADDR, "lines": [{"listing_id": str(lid), "qty": 1}], "coupon_code": "OLD10"}, headers=h)
    assert r.status_code == 422 and r.json()["detail"] == "This code has expired"
