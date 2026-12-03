import os
import uuid
from datetime import datetime, timedelta, timezone

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("AUTH_JWT_SECRET", "test-auth-secret")
os.environ["INTERNAL_TOKEN"] = "test-internal"

import jwt  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.db import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402

API = "/api/coupons/v1"


@pytest.fixture()
def ctx():
    url = os.environ.get("TEST_DATABASE_URL")
    engine = create_engine(url) if url else create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    S = sessionmaker(bind=engine, expire_on_commit=False)

    def _db():
        db = S()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _db
    with TestClient(app) as c:
        yield c, S
    app.dependency_overrides.clear()


def token(user_id: uuid.UUID | None = None) -> str:
    now = datetime.now(timezone.utc)
    uid = str(user_id or uuid.uuid4())
    return jwt.encode({"typ": "user", "sub": uid, "user_id": uid, "phone": "+919876543210", "role": "USER", "iat": now, "exp": now + timedelta(hours=1)},
                       "test-auth-secret", algorithm="HS256")


def auth(t: str) -> dict:
    return {"Authorization": f"Bearer {t}"}


def internal() -> dict:
    return {"X-Internal-Token": "test-internal"}
