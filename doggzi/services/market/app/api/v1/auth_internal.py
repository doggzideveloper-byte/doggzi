"""Called by services/auth (service-to-service only) right after a real OTP login, to re-point that
phone's earlier guest orders to the account that just logged in. Trusts X-Internal-Token, never
reachable through the gateway."""
import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import update
from sqlalchemy.orm import Session

from ...db import get_db
from ...models import Order
from .admin_internal import internal_only

router = APIRouter(prefix="/internal/auth", tags=["internal: auth"], dependencies=[Depends(internal_only)])


class LinkGuestIn(BaseModel):
    phone: str
    user_id: uuid.UUID


@router.post("/link-guest", summary="Re-point this phone's guest orders to the account that just logged in")
def link_guest(body: LinkGuestIn, db: Session = Depends(get_db)) -> dict:
    r = db.execute(
        update(Order).where(Order.customer_phone == body.phone, Order.is_guest.is_(True)).values(user_id=body.user_id, is_guest=False)
    )
    db.commit()
    return {"linked": r.rowcount}
