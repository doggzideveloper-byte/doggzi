"""Admin proxies for coupons, bundles and the real-image approval flow. Each one: ADMIN only,
forwards to the right internal path, and writes an audit entry."""
from .conftest import API, console

CP = f"{API}/coupons"
BD = f"{API}/bundles"


def test_coupons_require_admin(ctx):
    c, S, up = ctx
    assert c.get(CP, headers=console(roles=("OPS",))).status_code == 403
    assert c.get(CP, headers=console()).status_code == 200


def test_add_and_pause_coupon(ctx):
    c, S, up = ctx
    body = {"code": "winter20", "type": "percent", "value": 20, "min_order_paise": 0, "scope": "all", "first_order_only": False, "per_user_limit": 1,
            "valid_from": "2026-11-01T00:00:00Z", "valid_to": "2026-12-31T00:00:00Z", "active": True}
    r = c.post(CP, json=body, headers=console())
    assert r.status_code == 201 and up.calls[-1][:3] == ("POST", "coupons", "/coupons")

    r2 = c.patch(f"{CP}/{up.coupon['id']}", json={"active": False}, headers=console())
    assert r2.status_code == 200 and up.calls[-1][:3] == ("PATCH", "coupons", f"/coupons/{up.coupon['id']}")


def test_add_and_toggle_bundle(ctx):
    c, S, up = ctx
    body = {"name": "Christmas Bundle", "price_paise": 55900, "start_at": "2026-12-01T00:00:00Z", "end_at": "2026-12-31T00:00:00Z", "active": True,
            "items": [{"vertical": "fresh_food", "label": "2 x Fresh Food", "qty": 2}, {"vertical": "grooming", "ref": "dental-cleaning", "label": "Grooming"}, {"vertical": "accessory", "ref": "abc", "label": "Collar"}]}
    r = c.post(BD, json=body, headers=console())
    assert r.status_code == 201

    r2 = c.patch(f"{BD}/{up.bundle['id']}", json={"active": False}, headers=console())
    assert r2.status_code == 200 and up.calls[-1][:3] == ("PATCH", "bundles", f"/bundles/{up.bundle['id']}")


def test_bundle_orders_and_sub_order_patch(ctx):
    c, S, up = ctx
    orders = c.get(f"{BD}/orders", headers=console()).json()
    assert len(orders) == 1 and orders[0]["sub_orders"][0]["vertical"] == "fresh_food"

    sub_id = orders[0]["sub_orders"][0]["id"]
    r = c.patch(f"{BD}/sub-orders/{sub_id}", json={"status": "sent_to_kitchen"}, headers=console())
    assert r.status_code == 200 and up.calls[-1][:3] == ("PATCH", "bundles", f"/sub-orders/{sub_id}")


def test_listing_image_approval_and_barcode_import(ctx):
    c, S, up = ctx
    approvals = c.get(f"{API}/catalog/approvals", headers=console()).json()
    image_id = approvals["listing_images"][0]["id"]
    r = c.post(f"{API}/catalog/approvals/listing-images/{image_id}", json={"approve": True}, headers=console())
    assert r.status_code == 200 and r.json()["status"] == "approved"

    r2 = c.post(f"{API}/catalog/products/import-barcode", json={"product_id": "11111111-1111-1111-1111-111111111111", "barcode": "8901030826185"}, headers=console())
    assert r2.status_code == 200 and r2.json()["status"] == "imported"

    r3 = c.get(f"{API}/catalog/products/missing-images", headers=console())
    assert r3.status_code == 200 and r3.json()["count"] == 1
