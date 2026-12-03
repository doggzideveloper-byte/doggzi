import uuid
from datetime import datetime, timedelta, timezone

from .conftest import API, auth, internal, token


def _window():
    now = datetime.now(timezone.utc)
    return (now - timedelta(days=1)).isoformat(), (now + timedelta(days=30)).isoformat()


def _create(c, code="SAVE10", **over):
    frm, to = _window()
    body = {"code": code, "type": "percent", "value": 10, "max_discount_paise": 10000, "min_order_paise": 0,
            "scope": "all", "first_order_only": False, "total_limit": None, "per_user_limit": 1,
            "valid_from": frm, "valid_to": to, "active": True, **over}
    r = c.post(f"{API}/internal/admin/coupons", json=body, headers=internal())
    assert r.status_code == 201, r.text
    return r.json()


def test_validate_percent_with_cap(ctx):
    c, _ = ctx
    _create(c, code="SAVE10", max_discount_paise=500)
    uid = uuid.uuid4()
    r = c.post(f"{API}/validate", json={"code": "save10", "scope": "marketplace", "subtotal_paise": 100000}, headers=auth(token(uid)))
    assert r.status_code == 200
    body = r.json()
    assert body["valid"] is True
    assert body["discount_paise"] == 500  # 10% of 1000 would be 10000, capped at 500


def test_validate_flat(ctx):
    c, _ = ctx
    _create(c, code="FLAT50", type="flat", value=5000, max_discount_paise=None)
    r = c.post(f"{API}/validate", json={"code": "FLAT50", "scope": "services", "subtotal_paise": 20000}, headers=auth(token()))
    assert r.json() == {"valid": True, "reason": None, "message": None, "discount_paise": 5000}


def test_validate_reasons(ctx):
    c, _ = ctx
    frm_future = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    to_future = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    _create(c, code="NOTYET", valid_from=frm_future, valid_to=to_future)
    _create(c, code="MINORDER", min_order_paise=100000)
    _create(c, code="SVCONLY", scope="services")

    r = c.post(f"{API}/validate", json={"code": "NOPE", "scope": "all" if False else "marketplace", "subtotal_paise": 100}, headers=auth(token()))
    assert r.json()["reason"] == "not_found"

    r = c.post(f"{API}/validate", json={"code": "NOTYET", "scope": "marketplace", "subtotal_paise": 100}, headers=auth(token()))
    assert r.json()["reason"] == "expired"

    r = c.post(f"{API}/validate", json={"code": "MINORDER", "scope": "marketplace", "subtotal_paise": 100}, headers=auth(token()))
    assert r.json()["reason"] == "min_order"

    r = c.post(f"{API}/validate", json={"code": "SVCONLY", "scope": "marketplace", "subtotal_paise": 100}, headers=auth(token()))
    assert r.json()["reason"] == "scope_mismatch"


def test_redeem_enforces_per_user_limit(ctx):
    c, _ = ctx
    _create(c, code="ONECE", per_user_limit=1, total_limit=None)
    uid = uuid.uuid4()
    body = {"code": "ONECE", "scope": "marketplace", "subtotal_paise": 10000, "user_id": str(uid), "order_ref": "market:order-1"}
    r1 = c.post(f"{API}/internal/redeem", json=body, headers=internal())
    assert r1.status_code == 200, r1.text
    body2 = {**body, "order_ref": "market:order-2"}
    r2 = c.post(f"{API}/internal/redeem", json=body2, headers=internal())
    assert r2.status_code == 422
    assert r2.json()["detail"]["reason"] == "limit_reached"


def test_redeem_enforces_total_limit_across_users_sequential(ctx):
    """Two different users race for a coupon with total_limit=1. Only the first redemption commits;
    the second is rejected by the same check the row lock makes safe under real Postgres concurrency
    (sqlite here runs the two calls sequentially, which still proves the counting logic is correct)."""
    c, _ = ctx
    _create(c, code="LIMITED1", per_user_limit=None, total_limit=1)
    body_a = {"code": "LIMITED1", "scope": "bundle", "subtotal_paise": 55900, "user_id": str(uuid.uuid4()), "order_ref": "bundles:order-a"}
    body_b = {"code": "LIMITED1", "scope": "bundle", "subtotal_paise": 55900, "user_id": str(uuid.uuid4()), "order_ref": "bundles:order-b"}
    r1 = c.post(f"{API}/internal/redeem", json=body_a, headers=internal())
    assert r1.status_code == 200
    r2 = c.post(f"{API}/internal/redeem", json=body_b, headers=internal())
    assert r2.status_code == 422
    assert r2.json()["detail"]["reason"] == "limit_reached"


def test_admin_patch_pause(ctx):
    c, _ = ctx
    created = _create(c, code="PAUSEME")
    r = c.patch(f"{API}/internal/admin/coupons/{created['id']}", json={"active": False}, headers=internal())
    assert r.status_code == 200
    assert r.json()["active"] is False
    r2 = c.post(f"{API}/validate", json={"code": "PAUSEME", "scope": "marketplace", "subtotal_paise": 100}, headers=auth(token()))
    assert r2.json()["reason"] == "not_active"


def test_internal_endpoints_reject_missing_token(ctx):
    c, _ = ctx
    r = c.get(f"{API}/internal/admin/coupons")
    assert r.status_code == 403
