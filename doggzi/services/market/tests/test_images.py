"""Marketplace image pipeline: vendor upload/url-import, admin approval, and the barcode backfill report."""
import io
import uuid

from sqlalchemy import select

from app.models import Listing, Vendor

from .conftest import API, auth, console_token

V = f"{API}/vendor"
A = f"{API}/internal/admin"
H = {"X-Internal-Token": "test-internal"}


def _tiny_jpeg() -> bytes:
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (50, 50), (200, 120, 60)).save(buf, "JPEG")
    return buf.getvalue()


def _vendor_login(S):
    from app.models import VendorMember

    with S() as s:
        v = s.scalar(select(Vendor).where(Vendor.is_doggzi.is_(True)))
        lid = s.scalars(select(Listing).where(Listing.vendor_id == v.id)).first().id
        uid = uuid.uuid4()
        s.add(VendorMember(vendor_id=v.id, user_id=uid, phone="+919000000002", name="Meera", role="owner"))
        s.commit()
    return auth(console_token(uid)), lid


def test_upload_is_pending_then_admin_approves_and_it_shows_in_catalog(ctx):
    c, S = ctx
    headers, lid = _vendor_login(S)
    r = c.post(f"{V}/listings/{lid}/images", files={"file": ("photo.jpg", _tiny_jpeg(), "image/jpeg")}, headers=headers)
    assert r.status_code == 201, r.text
    img = r.json()["images"][0]
    assert img["status"] == "pending" and img["url"].startswith(f"/media/{lid}/")

    # not shown to shoppers yet
    browse = c.get(f"{API}/catalog", params={"pet_type": "dog"}).json()
    listed = next(i for i in browse["items"] if i["id"] == str(lid))
    assert listed["images"] == []

    decide = c.post(f"{A}/listing-images/{img['id']}/decide", json={"approve": True}, headers=H)
    assert decide.status_code == 200 and decide.json()["status"] == "approved"

    browse = c.get(f"{API}/catalog", params={"pet_type": "dog"}).json()
    listed = next(i for i in browse["items"] if i["id"] == str(lid))
    assert len(listed["images"]) == 1 and listed["images"][0]["url"] == img["url"]


def test_upload_rejects_non_image_bytes(ctx):
    c, S = ctx
    headers, lid = _vendor_login(S)
    r = c.post(f"{V}/listings/{lid}/images", files={"file": ("x.jpg", b"not a photo", "image/jpeg")}, headers=headers)
    assert r.status_code == 422


def test_missing_images_report_lists_everything_until_approved(ctx):
    c, S = ctx
    headers, lid = _vendor_login(S)
    report = c.get(f"{A}/catalog/missing-images", headers=H).json()
    assert report["count"] > 0 and any(row for row in report["listings"])

    r = c.post(f"{V}/listings/{lid}/images", files={"file": ("photo.jpg", _tiny_jpeg(), "image/jpeg")}, headers=headers).json()
    c.post(f"{A}/listing-images/{r['images'][0]['id']}/decide", json={"approve": True}, headers=H)

    report = c.get(f"{A}/catalog/missing-images", headers=H).json()
    with S() as s:
        sku = s.get(Listing, lid).sku
    assert all(row["sku"] != sku for row in report["listings"])
