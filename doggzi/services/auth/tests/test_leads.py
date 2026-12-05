import os

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("AUTH_JWT_SECRET", "test-auth-secret")
os.environ["ADMIN_PHONES"] = "9000000001"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.api.v1 import otp as otp_module  # noqa: E402
from app.core import ratelimit  # noqa: E402
from app.db import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Lead  # noqa: E402
from app.notify import get_sender  # noqa: E402

API = "/api/auth/v1"
H = {"X-Internal-Token": "test-internal"}


class FakeSender:
    def send(self, phone, code):
        pass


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

    monkeypatch.setattr(otp_module, "link_guest_orders", lambda phone, user_id: None)
    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[get_sender] = lambda: FakeSender()
    ratelimit.reset()
    with TestClient(app) as c:
        yield c, S
    app.dependency_overrides.clear()


def test_lead_saved_on_guest_checkout_before_payment(ctx):
    c, S = ctx
    r = c.post(f"{API}/guest", json={"name": "Priya Sharma", "phone": "9876500001", "lead_source": "marketplace",
                                      "lead_cart_value_paise": 22900, "lead_pincode": "122011", "lead_step": "contact"})
    assert r.status_code == 200
    with S() as db:
        lead = db.query(Lead).filter(Lead.phone == "+919876500001").one()
        assert lead.name == "Priya Sharma" and lead.source == "marketplace" and lead.status == "abandoned"
        assert lead.cart_value_paise == 22900 and lead.pincode == "122011" and lead.step == "contact"


def test_no_lead_without_a_source(ctx):
    c, S = ctx
    c.post(f"{API}/guest", json={"name": "Priya", "phone": "9876500002"})
    with S() as db:
        assert db.query(Lead).filter(Lead.phone == "+919876500002").count() == 0


def test_same_phone_again_updates_the_same_lead_no_duplicates(ctx):
    c, S = ctx
    c.post(f"{API}/guest", json={"name": "Priya", "phone": "9876500003", "lead_source": "marketplace", "lead_step": "contact"})
    c.post(f"{API}/guest", json={"name": "Priya S.", "phone": "9876500003", "lead_source": "services", "lead_step": "review"})
    with S() as db:
        rows = db.query(Lead).filter(Lead.phone == "+919876500003").all()
        assert len(rows) == 1
        assert rows[0].name == "Priya S." and rows[0].source == "services" and rows[0].step == "review"


def test_lead_linked_to_order_when_paid(ctx):
    c, S = ctx
    c.post(f"{API}/guest", json={"name": "Priya", "phone": "9876500004", "lead_source": "marketplace"})
    r = c.post(f"{API}/internal/leads/mark-paid", json={"phone": "9876500004", "order_ref": "market:abc123"}, headers=H)
    assert r.status_code == 200 and r.json()["linked"] is True
    with S() as db:
        lead = db.query(Lead).filter(Lead.phone == "+919876500004").one()
        assert lead.status == "paid" and lead.order_ref == "market:abc123"


def test_renewed_abandoned_attempt_never_downgrades_a_paid_lead(ctx):
    c, S = ctx
    c.post(f"{API}/guest", json={"name": "Priya", "phone": "9876500005", "lead_source": "marketplace"})
    c.post(f"{API}/internal/leads/mark-paid", json={"phone": "9876500005", "order_ref": "market:xyz"}, headers=H)
    c.post(f"{API}/guest", json={"name": "Priya", "phone": "9876500005", "lead_source": "services"})
    with S() as db:
        assert db.query(Lead).filter(Lead.phone == "+919876500005").one().status == "paid"


def test_ops_can_mark_contacted_or_not_interested(ctx):
    c, S = ctx
    c.post(f"{API}/guest", json={"name": "Priya", "phone": "9876500006", "lead_source": "marketplace"})
    with S() as db:
        lid = str(db.query(Lead).filter(Lead.phone == "+919876500006").one().id)
    r = c.patch(f"{API}/internal/leads/{lid}", json={"status": "contacted"}, headers=H)
    assert r.status_code == 200 and r.json()["status"] == "contacted"


def test_cannot_mark_an_already_paid_lead(ctx):
    c, S = ctx
    c.post(f"{API}/guest", json={"name": "Priya", "phone": "9876500007", "lead_source": "marketplace"})
    c.post(f"{API}/internal/leads/mark-paid", json={"phone": "9876500007", "order_ref": "market:p1"}, headers=H)
    with S() as db:
        lid = str(db.query(Lead).filter(Lead.phone == "+919876500007").one().id)
    assert c.patch(f"{API}/internal/leads/{lid}", json={"status": "contacted"}, headers=H).status_code == 409


def test_leads_list_requires_internal_token(ctx):
    c, _ = ctx
    assert c.get(f"{API}/internal/leads").status_code == 403
    assert c.get(f"{API}/internal/leads", headers=H).status_code == 200
