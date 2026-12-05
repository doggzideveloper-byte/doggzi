import uuid
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import jwt

from app.models import Booking

from .conftest import API, PETS, SESSION, auth
from .test_provider import P, _accept, _provider

IST = ZoneInfo("Asia/Kolkata")
ADDR = {"line1": "Flat 12B", "line2": "Sector 56", "city": "Gurgaon", "pincode": "122011"}


def guest_token(phone: str = "+919876543210", name: str = "Priya Sharma", guest_id: uuid.UUID | None = None) -> str:
    now = datetime.now(timezone.utc)
    gid = str(guest_id or uuid.uuid4())
    return jwt.encode({"typ": "guest", "guest_id": gid, "phone": phone, "name": name, "iat": now, "exp": now + timedelta(hours=3)}, "test-auth-secret", algorithm="HS256")


def _slot(client, day=1, slot_i=0):
    d = (datetime.now(IST).date() + timedelta(days=day)).isoformat()
    return client.get(f"{API}/slots", params={"date": d}).json()[slot_i]


def test_guest_can_book_an_unclaimed_pet_without_otp(client):
    h = auth(guest_token())
    pet = str(PETS.own(None))  # unclaimed guest pet, same as a fresh Pet Passport with no login yet
    slot = _slot(client)
    r = client.post(f"{API}/bookings", json={"pet_id": pet, "slot_id": slot["id"], "item_slugs": ["bath-blow-dry"], "address": ADDR, "customer_name": "Priya Sharma"}, headers=h)
    assert r.status_code == 201, r.text
    b = r.json()
    assert b["is_guest"] is True and b["phone_verified"] is False


def test_phone_change_before_booking_is_just_a_new_guest_token(client):
    """"Change number" in the UI = a fresh /guest call = a new token. The booking doesn't exist yet,
    so whichever token is current when it's created is what sticks."""
    pet = str(PETS.own(None))
    slot = _slot(client, slot_i=5)
    first = guest_token(phone="+919876500010")
    second = guest_token(phone="+919876511110")
    r = client.post(f"{API}/bookings", json={"pet_id": pet, "slot_id": slot["id"], "item_slugs": ["bath-blow-dry"], "address": ADDR, "customer_name": "Priya"}, headers=auth(second))
    assert r.status_code == 201
    bid = r.json()["id"]
    with SESSION["S"]() as s:
        row = s.get(Booking, uuid.UUID(bid))
        assert row.customer_phone == "+919876511110"  # the SECOND number, never the first


def test_guest_booking_requires_a_name(client):
    h = auth(guest_token())
    pet = str(PETS.own(None))
    slot = _slot(client, slot_i=1)
    r = client.post(f"{API}/bookings", json={"pet_id": pet, "slot_id": slot["id"], "item_slugs": ["bath-blow-dry"], "address": ADDR}, headers=h)
    assert r.status_code == 422


def test_logged_in_booking_is_verified_immediately_not_guest(client):
    from .conftest import token

    uid = uuid.uuid4()
    h = auth(token(user_id=uid))
    pet = str(PETS.own(uid))
    slot = _slot(client, slot_i=2)
    r = client.post(f"{API}/bookings", json={"pet_id": pet, "slot_id": slot["id"], "item_slugs": ["bath-blow-dry"], "address": ADDR}, headers=h)
    b = r.json()
    assert b["is_guest"] is False and b["phone_verified"] is True


def test_guest_phone_verified_only_once_payment_is_collected(client):
    """Services is pay-after-service: the provider's "payment collected" step is this flow's
    equivalent of a Razorpay capture, since there's no prepayment at booking time."""
    pid, ph = _provider()
    h = auth(guest_token(phone="+919876500001", name="Priya Sharma"))
    pet = str(PETS.own(None))
    slot = _slot(client, slot_i=3)
    bid = client.post(f"{API}/bookings", json={"pet_id": pet, "slot_id": slot["id"], "item_slugs": ["bath-blow-dry"], "address": ADDR, "customer_name": "Priya Sharma"}, headers=h).json()["id"]
    assert client.get(f"{API}/bookings/{bid}/codes", headers=h).json()["start"] is None  # not assigned yet

    job = _accept(client, ph)
    assert job["id"] == bid
    c = client.get(f"{API}/bookings/{bid}/codes", headers=h).json()
    j = f"{P}/jobs/{bid}"
    client.post(f"{j}/travel", headers=ph)
    client.post(f"{j}/arrive", headers=ph)
    client.post(f"{j}/start", json={"code": c["start"]}, headers=ph)
    client.post(f"{j}/checklist", json={"done": [True]}, headers=ph)
    client.post(f"{j}/complete", json={"code": c["end"]}, headers=ph)

    with SESSION["S"]() as s:
        assert s.get(Booking, uuid.UUID(bid)).phone_verified is False  # completed, but not paid yet

    fin = client.post(f"{j}/collect", json={"mode": "UPI"}, headers=ph).json()
    assert fin["step"] == "done"
    with SESSION["S"]() as s:
        assert s.get(Booking, uuid.UUID(bid)).phone_verified is True


def test_link_guest_bookings_repoints_user_id_on_real_login(client):
    phone = "+919876500002"
    h = auth(guest_token(phone=phone))
    pet = str(PETS.own(None))
    slot = _slot(client, slot_i=4)
    bid = client.post(f"{API}/bookings", json={"pet_id": pet, "slot_id": slot["id"], "item_slugs": ["bath-blow-dry"], "address": ADDR, "customer_name": "Priya"}, headers=h).json()["id"]

    real_user_id = uuid.uuid4()
    r = client.post(f"{API}/internal/auth/link-guest", json={"phone": phone, "user_id": str(real_user_id)}, headers={"X-Internal-Token": "test-internal"})
    assert r.status_code == 200 and r.json()["linked"] == 1
    with SESSION["S"]() as s:
        row = s.get(Booking, uuid.UUID(bid))
        assert str(row.user_id) == str(real_user_id) and row.is_guest is False
        assert row.phone_verified is False  # linking doesn't retroactively verify an unpaid booking


def test_link_guest_internal_endpoint_requires_token(client):
    assert client.post(f"{API}/internal/auth/link-guest", json={"phone": "+919876500000", "user_id": str(uuid.uuid4())}).status_code == 403
