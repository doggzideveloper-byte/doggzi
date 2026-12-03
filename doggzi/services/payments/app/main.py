from fastapi import APIRouter, FastAPI

from .api.v1 import internal, payment_links, webhooks

PREFIX = "/api/payments"
app = FastAPI(title="Doggzi payments", version="1.0.0",
              description="Razorpay checkout, verification, refunds, payment links and the website payment webhook. "
                          "RAZORPAY_MODE=mock until live keys are set. market calls the /internal/ routes to create "
                          "orders, verify checkout, and issue refunds; services/admin calls /internal/payment-links; "
                          "Razorpay calls /webhooks/razorpay directly.",
              docs_url=f"{PREFIX}/docs", openapi_url=f"{PREFIX}/openapi.json")
v1 = APIRouter(prefix=f"{PREFIX}/v1")
v1.include_router(internal.router)
v1.include_router(payment_links.router)
v1.include_router(webhooks.router)
app.include_router(v1)


@app.get(f"{PREFIX}/healthz", tags=["ops"])
def healthz() -> dict:
    return {"ok": True, "service": "payments"}
