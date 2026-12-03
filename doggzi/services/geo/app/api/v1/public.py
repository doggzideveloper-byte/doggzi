from fastapi import APIRouter, HTTPException, Query, Request, status

from ...core import cache
from ...core.config import get_settings
from .providers import GeoProviderError, reverse

router = APIRouter(tags=["geo"])


def _rate_limit(request: Request) -> None:
    s = get_settings()
    ip = request.client.host if request.client else "unknown"
    n = cache.incr_with_ttl(f"geo:rl:{ip}", 60)
    if n > s.rate_limit_per_minute:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many location lookups. Please wait a minute and try again.")


@router.get("/reverse", summary="Reverse-geocode a lat/lng into pincode, area and city")
def reverse_geocode(request: Request, lat: float = Query(ge=6, le=38), lng: float = Query(ge=68, le=98)) -> dict:
    # India-only bounding box; outside it this isn't a Delhi NCR location we can serve.
    _rate_limit(request)
    s = get_settings()
    key = f"geo:rev:{round(lat, 3)}:{round(lng, 3)}"
    hit = cache.get(key)
    if hit is not None:
        return {**hit, "lat": lat, "lng": lng}
    try:
        out = reverse(lat, lng, s)
    except GeoProviderError:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Couldn't look up that location. Please type your address instead.")
    cache.set(key, out, s.reverse_cache_seconds)
    return {**out, "lat": lat, "lng": lng}


@router.get("/serviceable", summary="Is this pincode in our Delhi NCR / Mumbai service zones?")
def serviceable(pincode: str = Query(pattern=r"^\d{6}$")) -> dict:
    s = get_settings()
    if pincode in s.pincodes:
        return {"serviceable": True, "message": None}
    return {"serviceable": False, "message": "We don't deliver to this pincode yet — we're currently in Gurgaon, Noida and South Delhi."}
