import os

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("AUTH_JWT_SECRET", "test-auth-secret")
os.environ["ADMIN_PHONES"] = "9000000001"

import bcrypt  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.core import ratelimit  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.db import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import MasterOtpAudit  # noqa: E402
from app.notify import get_sender  # noqa: E402
from app.seed_demo import seed  # noqa: E402

API = "/api/auth/v1"
TEST_MASTER_CODE = "424242"  # test-only value; never the real production code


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
    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[get_sender] = lambda: sender
    ratelimit.reset()
    s = get_settings()
    monkeypatch.setattr(s, "master_otp_enabled", True)
    monkeypatch.setattr(s, "master_otp_hash", bcrypt.hashpw(TEST_MASTER_CODE.encode(), bcrypt.gensalt()).decode())
    monkeypatch.setattr(s, "demo_phones", "9000000001,9000000002")
    with TestClient(app) as c:
        yield c, sender, s, S
    app.dependency_overrides.clear()


def test_demo_number_master_code_works_with_no_sms_sent(ctx):
    c, sender, _, _ = ctx
    r = c.post(f"{API}/otp/request", json={"phone": "9000000001"})
    assert r.status_code == 200 and r.json()["sent"] is True and r.json()["dev_code"] is None
    assert sender.sent == []
    r2 = c.post(f"{API}/otp/verify", json={"phone": "9000000001", "code": TEST_MASTER_CODE})
    assert r2.status_code == 200, r2.text


def test_demo_number_wrong_code_fails(ctx):
    c, sender, _, _ = ctx
    c.post(f"{API}/otp/request", json={"phone": "9000000002"})
    r = c.post(f"{API}/otp/verify", json={"phone": "9000000002", "code": "000000"})
    assert r.status_code == 400
    assert sender.sent == []


def test_real_number_real_otp_works(ctx):
    c, sender, _, _ = ctx
    c.post(f"{API}/otp/request", json={"phone": "9876543210"})
    assert sender.sent  # a real code was actually sent for a non-demo number
    phone, code = sender.sent[-1]
    r = c.post(f"{API}/otp/verify", json={"phone": phone, "code": code})
    assert r.status_code == 200, r.text


def test_real_number_master_code_also_works(ctx):
    c, sender, _, _ = ctx
    c.post(f"{API}/otp/request", json={"phone": "9876543299"})
    assert sender.sent  # the real SMS still goes out; the master code is just an alternate way in
    r = c.post(f"{API}/otp/verify", json={"phone": "9876543299", "code": TEST_MASTER_CODE})
    assert r.status_code == 200, r.text


def test_master_otp_disabled_fails_everywhere(ctx, monkeypatch):
    c, sender, s, _ = ctx
    monkeypatch.setattr(s, "master_otp_enabled", False)
    c.post(f"{API}/otp/request", json={"phone": "9876500001"})
    r = c.post(f"{API}/otp/verify", json={"phone": "9876500001", "code": TEST_MASTER_CODE})
    assert r.status_code == 400
    # a demo number now also needs a real OTP -- the demo shortcut itself is gated on master-otp being on
    c.post(f"{API}/otp/request", json={"phone": "9000000001"})
    assert sender.sent[-1][0] == "+919000000001"


def test_master_code_rate_limit_locks_after_five_wrong_attempts(ctx):
    c, sender, _, _ = ctx
    phone = "9876500002"
    c.post(f"{API}/otp/request", json={"phone": phone})
    statuses = [c.post(f"{API}/otp/verify", json={"phone": phone, "code": "000000"}).status_code for _ in range(5)]
    assert all(st == 400 for st in statuses)
    locked = c.post(f"{API}/otp/verify", json={"phone": phone, "code": TEST_MASTER_CODE})
    assert locked.status_code == 423  # locked even against the CORRECT master code


def test_master_code_rate_limit_is_also_per_ip(ctx):
    c, sender, _, _ = ctx
    for phone in ("9876500010", "9876500011", "9876500012", "9876500013", "9876500014"):
        c.post(f"{API}/otp/request", json={"phone": phone})
        assert c.post(f"{API}/otp/verify", json={"phone": phone, "code": "000000"}).status_code == 400
    # a brand new number from the same IP (TestClient uses one fixed client IP) is now locked too
    c.post(f"{API}/otp/request", json={"phone": "9876500015"})
    r = c.post(f"{API}/otp/verify", json={"phone": "9876500015", "code": TEST_MASTER_CODE})
    assert r.status_code == 423


def test_master_code_login_is_audited_with_masked_phone_and_never_logs_the_code(ctx):
    c, sender, _, S = ctx
    phone = "9876500003"
    c.post(f"{API}/otp/request", json={"phone": phone})
    r = c.post(f"{API}/otp/verify", json={"phone": phone, "code": TEST_MASTER_CODE})
    assert TEST_MASTER_CODE not in r.text
    with S() as db:
        rows = db.query(MasterOtpAudit).all()
        assert len(rows) == 1
        assert rows[0].app == "website"
        assert rows[0].phone_masked.startswith("+91 98xxx")
        assert TEST_MASTER_CODE not in rows[0].phone_masked
        assert TEST_MASTER_CODE not in rows[0].ip


def test_real_otp_login_is_not_audited_as_master_code(ctx):
    c, sender, _, S = ctx
    c.post(f"{API}/otp/request", json={"phone": "9876500004"})
    phone, code = sender.sent[-1]
    c.post(f"{API}/otp/verify", json={"phone": phone, "code": code})
    with S() as db:
        assert db.query(MasterOtpAudit).count() == 0


def test_console_login_also_accepts_the_master_code(ctx):
    c, sender, _, S = ctx
    with S() as db:
        seed(db)  # seeds +919000000005 with PROVIDER+VENDOR console roles
    r = c.post(f"{API}/console/otp/request", json={"phone": "9000000005"})
    assert r.status_code == 200
    r2 = c.post(f"{API}/console/otp/verify", json={"phone": "9000000005", "code": TEST_MASTER_CODE})
    assert r2.status_code == 200, r2.text
    assert r2.json()["user"]["roles"] == ["PROVIDER", "VENDOR"]
    with S() as db:
        rows = db.query(MasterOtpAudit).all()
        assert len(rows) == 1 and rows[0].app == "console"
