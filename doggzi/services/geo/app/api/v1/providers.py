"""Reverse-geocoding providers, behind one shared interface. Each returns
{"pincode": str|None, "area": str|None, "city": str|None} or raises GeoProviderError
on failure — callers turn that into a friendly 502, never leaking raw provider text.
"""
import httpx

from ...core.config import Settings


class GeoProviderError(Exception):
    pass


def _first(*vals: str | None) -> str | None:
    for v in vals:
        if v:
            return v
    return None


def nominatim_reverse(lat: float, lng: float, settings: Settings) -> dict:
    try:
        r = httpx.get(
            f"{settings.nominatim_base_url}/reverse",
            params={"format": "jsonv2", "lat": lat, "lon": lng, "zoom": 18, "addressdetails": 1},
            headers={"User-Agent": settings.nominatim_user_agent},
            timeout=5,
        )
        r.raise_for_status()
        data = r.json()
    except (httpx.HTTPError, ValueError) as e:
        raise GeoProviderError("nominatim lookup failed") from e
    addr = data.get("address") or {}
    return {
        "pincode": addr.get("postcode"),
        "area": _first(addr.get("suburb"), addr.get("neighbourhood"), addr.get("road")),
        "city": _first(addr.get("city"), addr.get("town"), addr.get("state_district")),
    }


def google_reverse(lat: float, lng: float, settings: Settings) -> dict:
    try:
        r = httpx.get(
            "https://maps.googleapis.com/maps/api/geocode/json",
            params={"latlng": f"{lat},{lng}", "key": settings.google_maps_key},
            timeout=5,
        )
        r.raise_for_status()
        data = r.json()
    except (httpx.HTTPError, ValueError) as e:
        raise GeoProviderError("google lookup failed") from e
    if data.get("status") != "OK" or not data.get("results"):
        raise GeoProviderError(f"google status: {data.get('status')}")
    pincode = area = city = None
    for comp in data["results"][0].get("address_components", []):
        types = comp.get("types", [])
        if "postal_code" in types and not pincode:
            pincode = comp.get("long_name")
        elif "sublocality" in types and not area:
            area = comp.get("long_name")
        elif "locality" in types and not city:
            city = comp.get("long_name")
    return {"pincode": pincode, "area": area, "city": city}


def reverse(lat: float, lng: float, settings: Settings) -> dict:
    if settings.geo_provider == "google":
        return google_reverse(lat, lng, settings)
    return nominatim_reverse(lat, lng, settings)
