import os

os.environ.setdefault("REDIS_URL", "")
os.environ.setdefault("RATE_LIMIT_PER_MINUTE", "30")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core import cache  # noqa: E402
from app.main import app  # noqa: E402

API = "/api/geo/v1"


@pytest.fixture()
def client():
    cache.clear()
    with TestClient(app) as c:
        yield c
