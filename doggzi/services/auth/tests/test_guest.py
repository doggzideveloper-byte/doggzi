import os

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("AUTH_JWT_SECRET", "test-auth-secret")
os.environ["ADMIN_PHONES"] = "9000000001"

import jwt  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.api.v1 import otp as otp_module  # noqa: E402
from app.core import ratelimit  # noqa: E402
from app.db import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.notify import get_sender  # noqa: E402

API = "/api/auth/v1"


class FakeSender:
    def __init__(self):
        self.sent: list[tuple[str, str]] = []

    def send(self, phone, code):
        self.sent.append((phone, code))


@pytest.fixture()
def ctx(monkeypatch):
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    S = sessionmaker(bind=engine, expire_on_commit=False)

    def _db():
        db = S()
        try:
            yield db
        finally:
            db.close()

    sender = FakeSender()
    links: list[tuple[str, str]] = []
    monkeypatch.setattr(otp_module, "link_guest_orders", lambda phone, user_id: links.append((phone, str(user_id))))
    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[get_sender] = lambda: sender
    ratelimit.reset()
    with TestClient(app) as c:
        yield c, sender, links
    app.dependency_overrides.clear()


def test_guest_token_has_no_persistence_and_is_distinct_each_call(ctx):
    c, _, _ = ctx
    r1 = c.post(f"{API}/guest", json={"name": "Priya Sharma", "phone": "9876543210"})
    assert r1.status_code == 200, r1.text
    r2 = c.post(f"{API}/guest", json={"name": "Priya Sharma", "phone": "9876543210"})
    claims1 = jwt.decode(r1.json()["access_token"], "test-auth-secret", algorithms=["HS256"])
    claims2 = jwt.decode(r2.json()["access_token"], "test-auth-secret", algorithms=["HS256"])
    assert claims1["typ"] == "guest" and claims1["phone"] == "+919876543210" and claims1["name"] == "Priya Sharma"
    assert claims1["guest_id"] != claims2["guest_id"]  # "Change number" = a fresh identity, nothing to update


def test_guest_requires_name_and_valid_phone(ctx):
    c, _, _ = ctx
    assert c.post(f"{API}/guest", json={"name": "", "phone": "9876543210"}).status_code == 422
    assert c.post(f"{API}/guest", json={"name": "Priya", "phone": "12345"}).status_code == 422


def test_guest_email_optional_but_validated(ctx):
    c, _, _ = ctx
    assert c.post(f"{API}/guest", json={"name": "Priya", "phone": "9876543210"}).status_code == 200
    assert c.post(f"{API}/guest", json={"name": "Priya", "phone": "9876543210", "email": "not-an-email"}).status_code == 422
    r = c.post(f"{API}/guest", json={"name": "Priya", "phone": "9876543210", "email": "priya@example.com"})
    assert r.json()["guest"]["email"] == "priya@example.com"


def test_guest_token_is_rate_limited_per_ip(ctx, monkeypatch):
    c, _, _ = ctx
    monkeypatch.setattr(otp_module.get_settings(), "guest_requests_per_ip", 2)
    codes = [c.post(f"{API}/guest", json={"name": "Priya", "phone": "9876543210"}).status_code for _ in range(3)]
    assert codes == [200, 200, 429]


def test_real_login_links_guest_orders_by_phone(ctx):
    c, sender, links = ctx
    c.post(f"{API}/otp/request", json={"phone": "9876543299"})
    code = sender.sent[-1][1]
    r = c.post(f"{API}/otp/verify", json={"phone": "9876543299", "code": code})
    assert r.status_code == 200
    assert links == [("+919876543299", r.json()["user"]["id"])]
