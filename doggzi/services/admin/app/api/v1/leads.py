"""Leads / abandoned checkouts: name+phone captured before payment (from auth), plus orders and
bookings that never got paid (invisible on the main Orders/Bookings boards since no sub-order or
dispatch exists yet for them). Marking contacted/not interested is OPS+ADMIN; CSV export is ADMIN only."""
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ...core.access import Staff, staff
from ...core.audit import record
from ...core.upstream import Upstream, get_upstream
from ...db import get_db

router = APIRouter(tags=["leads"])

STATUS_LABEL = {"abandoned": "Abandoned", "paid": "Paid", "contacted": "Contacted", "not_interested": "Not interested"}


def leads_data(who: Staff, up: Upstream) -> list[dict]:
    with ThreadPoolExecutor(3) as ex:
        fl = ex.submit(up.get, "auth", "/leads")
        fo = ex.submit(up.get, "market", "/orders/pending")
        fb = ex.submit(up.get, "booking", "/bookings/pending")
        leads, orders, bookings = fl.result(), fo.result(), fb.result()
    rows = [{
        "id": l["id"], "kind": "lead", "name": l["name"], "phone": who.phone(l["phone"]), "email": l["email"], "source": l["source"],
        "cart_value_paise": l["cart_value_paise"], "pincode": l["pincode"], "step": l["step"], "status": l["status"], "status_label": STATUS_LABEL.get(l["status"], l["status"]),
        "order_ref": l["order_ref"], "created_at": l["created_at"], "updated_at": l["updated_at"],
    } for l in leads]
    for o in orders:
        rows.append({"id": o["id"], "kind": "pending_order", "name": o["customer_name"], "phone": who.phone(o["customer_phone"]), "email": None, "source": o["source"],
                      "cart_value_paise": o["total_paise"], "pincode": o["pincode"], "step": "pay", "status": o["status"],
                      "status_label": "Payment pending" if o["status"] == "pending_payment" else "Expired", "order_ref": f"market:{o['id']}",
                      "created_at": o["created_at"], "updated_at": o["updated_at"]})
    for b in bookings:
        rows.append({"id": b["id"], "kind": "pending_booking", "name": b["customer_name"], "phone": who.phone(b["customer_phone"]), "email": None, "source": b["source"],
                      "cart_value_paise": b["total_paise"], "pincode": b["pincode"], "step": "pay", "status": b["status"],
                      "status_label": "Payment pending" if b["status"] == "payment_pending" else "Expired", "order_ref": f"booking:{b['id']}",
                      "created_at": b["created_at"], "updated_at": b["updated_at"]})
    rows.sort(key=lambda r: r["updated_at"], reverse=True)
    return rows


@router.get("/leads", summary="Leads plus never-paid orders/bookings, newest first")
def leads(who: Staff = Depends(staff), up: Upstream = Depends(get_upstream)) -> list[dict]:
    return leads_data(who, up)


class LeadStatusIn(BaseModel):
    status: Literal["contacted", "not_interested", "abandoned"]


@router.patch("/leads/{lead_id}", summary="Mark a lead contacted / not interested")
def patch_lead(lead_id: uuid.UUID, body: LeadStatusIn, who: Staff = Depends(staff), up: Upstream = Depends(get_upstream), db: Session = Depends(get_db)) -> dict:
    r = up.patch("auth", f"/leads/{lead_id}", {"status": body.status})
    record(db, who, "Leads", f"Marked {who.phone(r['phone'])} as {STATUS_LABEL.get(body.status, body.status)}", target=r["phone"], after=STATUS_LABEL.get(body.status, body.status))
    return {**r, "phone": who.phone(r["phone"]), "status_label": STATUS_LABEL.get(r["status"], r["status"])}
