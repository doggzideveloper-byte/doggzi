import httpx
import pytest

from app.api.v1 import providers
from app.core.config import get_settings
from .conftest import API


class _FakeResponse:
    def __init__(self, json_data: dict, status_code: int = 200):
        self._json = json_data
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError("boom", request=None, response=self)

    def json(self):
        return self._json


NOMINATIM_FIXTURE = {"address": {"postcode": "122018", "suburb": "DLF Phase 3", "city": "Gurugram"}}
GOOGLE_FIXTURE = {
    "status": "OK",
    "results": [
        {
            "address_components": [
                {"long_name": "122018", "types": ["postal_code"]},
                {"long_name": "DLF Phase 3", "types": ["sublocality"]},
                {"long_name": "Gurugram", "types": ["locality"]},
            ]
        }
    ],
}


def test_nominatim_parses_fixture(monkeypatch):
    monkeypatch.setattr(httpx, "get", lambda *a, **k: _FakeResponse(NOMINATIM_FIXTURE))
    out = providers.nominatim_reverse(28.49, 77.08, get_settings())
    assert out == {"pincode": "122018", "area": "DLF Phase 3", "city": "Gurugram"}


def test_google_parses_fixture(monkeypatch):
    monkeypatch.setattr(httpx, "get", lambda *a, **k: _FakeResponse(GOOGLE_FIXTURE))
    out = providers.google_reverse(28.49, 77.08, get_settings())
    assert out == {"pincode": "122018", "area": "DLF Phase 3", "city": "Gurugram"}


def test_reverse_endpoint_happy_path(client, monkeypatch):
    monkeypatch.setattr(httpx, "get", lambda *a, **k: _FakeResponse(NOMINATIM_FIXTURE))
    r = client.get(f"{API}/reverse", params={"lat": 28.49, "lng": 77.08})
    assert r.status_code == 200
    body = r.json()
    assert body["pincode"] == "122018"
    assert body["lat"] == 28.49 and body["lng"] == 77.08


def test_reverse_bounds_validation(client):
    r = client.get(f"{API}/reverse", params={"lat": 51.5, "lng": -0.1})  # London, outside the India bbox
    assert r.status_code == 422


def test_provider_failure_is_a_friendly_502(client, monkeypatch):
    def boom(*a, **k):
        raise httpx.ConnectError("no network")

    monkeypatch.setattr(httpx, "get", boom)
    r = client.get(f"{API}/reverse", params={"lat": 28.49, "lng": 77.08})
    assert r.status_code == 502
    assert "address" in r.json()["detail"].lower()


def test_rate_limit_blocks_after_threshold(client, monkeypatch):
    monkeypatch.setattr(httpx, "get", lambda *a, **k: _FakeResponse(NOMINATIM_FIXTURE))
    get_settings().rate_limit_per_minute if False else None  # settings is lru_cached; override via monkeypatch below
    import app.api.v1.public as public_mod

    monkeypatch.setattr(public_mod, "get_settings", lambda: _settings_with(rate_limit_per_minute=2))
    for i in range(2):
        r = client.get(f"{API}/reverse", params={"lat": 28.49 + i * 0.01, "lng": 77.08})
        assert r.status_code == 200
    r = client.get(f"{API}/reverse", params={"lat": 28.6, "lng": 77.2})
    assert r.status_code == 429


def _settings_with(**overrides):
    s = get_settings()
    return s.model_copy(update=overrides)


@pytest.mark.parametrize("pincode,expected", [("122001", True), ("201301", True), ("110048", True), ("999999", False)])
def test_serviceable(client, pincode, expected):
    r = client.get(f"{API}/serviceable", params={"pincode": pincode})
    assert r.status_code == 200
    body = r.json()
    assert body["serviceable"] is expected
    assert (body["message"] is None) is expected
