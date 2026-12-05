"""Booking creation applies a coupon's discount server-side, via a call to the coupons service.
The coupons service itself is mocked here — its own behaviour is covered by services/coupons/tests."""
from unittest.mock import patch

from .conftest import API, PETS, auth, token
from .test_booking import ADDR, _me, _slot, _tomorrow


def test_valid_coupon_reduces_total(client):
    h, pet = _me()
    s = _slot(client)
    item = next(i for i in client.get(f"{API}/catalog", params={"pet_type": "dog"}).json()["items"] if i["slug"] == "dental-cleaning")
    body = {"pet_id": pet, "slot_id": s["id"], "item_slugs": ["dental-cleaning"], "address": ADDR, "coupon_code": "welcome50"}
    with patch("app.core.coupons.httpx.post") as post:
        post.return_value.status_code = 200
        post.return_value.json.return_value = {"discount_paise": 5000, "coupon_id": "11111111-1111-1111-1111-111111111111"}
        r = client.post(f"{API}/bookings", json=body, headers=h)
    assert r.status_code == 201, r.text
    out = r.json()["booking"]
    assert out["discount_paise"] == 5000 and out["coupon_code"] == "WELCOME50" and out["total_paise"] == item["price_paise"] - 5000
    call_kwargs = post.call_args.kwargs
    assert call_kwargs["json"]["code"] == "WELCOME50" and call_kwargs["json"]["scope"] == "services" and call_kwargs["json"]["order_ref"] == f"booking:{out['id']}"


def test_invalid_coupon_blocks_booking(client):
    h, pet = _me()
    s = _slot(client)
    body = {"pet_id": pet, "slot_id": s["id"], "item_slugs": ["dental-cleaning"], "address": ADDR, "coupon_code": "OLD10"}
    with patch("app.core.coupons.httpx.post") as post:
        post.return_value.status_code = 422
        post.return_value.json.return_value = {"detail": {"reason": "expired", "message": "This code has expired"}}
        r = client.post(f"{API}/bookings", json=body, headers=h)
    assert r.status_code == 422 and r.json()["detail"] == "This code has expired"
    # the slot wasn't consumed by the rejected attempt
    assert next(x for x in client.get(f"{API}/slots", params={"date": _tomorrow()}).json() if x["id"] == s["id"])["available"] is True
