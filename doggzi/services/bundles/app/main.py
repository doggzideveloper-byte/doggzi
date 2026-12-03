from fastapi import APIRouter, FastAPI

from .api.v1 import internal_admin, public

PREFIX = "/api/bundles"
app = FastAPI(title="Doggzi bundles", version="1.0.0", description="Seasonal bundles (the Christmas Bundle): one payment creates linked sub-orders across fresh-food, grooming and marketplace.",
              docs_url=f"{PREFIX}/docs", openapi_url=f"{PREFIX}/openapi.json")
v1 = APIRouter(prefix=f"{PREFIX}/v1")
v1.include_router(public.router)
v1.include_router(internal_admin.router)
app.include_router(v1)


@app.get(f"{PREFIX}/healthz", tags=["ops"])
def healthz() -> dict:
    return {"ok": True, "service": "bundles"}
