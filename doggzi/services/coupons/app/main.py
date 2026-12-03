from fastapi import APIRouter, FastAPI

from .api.v1 import internal, internal_admin, public

PREFIX = "/api/coupons"
app = FastAPI(title="Doggzi coupons", version="1.0.0", description="Coupon codes shared by Services, Marketplace and the Christmas Bundle checkouts.",
              docs_url=f"{PREFIX}/docs", openapi_url=f"{PREFIX}/openapi.json")
v1 = APIRouter(prefix=f"{PREFIX}/v1")
v1.include_router(public.router)
v1.include_router(internal.router)
v1.include_router(internal_admin.router)
app.include_router(v1)


@app.get(f"{PREFIX}/healthz", tags=["ops"])
def healthz() -> dict:
    return {"ok": True, "service": "coupons"}
