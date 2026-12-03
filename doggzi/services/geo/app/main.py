from fastapi import APIRouter, FastAPI

from .api.v1 import public

PREFIX = "/api/geo"
app = FastAPI(title="Doggzi geo", version="1.0.0", description="Reverse-geocoding + serviceable-zone check for address forms. No DB; Redis-cached and rate-limited.", docs_url=f"{PREFIX}/docs", openapi_url=f"{PREFIX}/openapi.json")
v1 = APIRouter(prefix=f"{PREFIX}/v1")
v1.include_router(public.router)
app.include_router(v1)


@app.get(f"{PREFIX}/healthz", tags=["ops"])
def healthz() -> dict:
    return {"ok": True, "service": "geo"}
