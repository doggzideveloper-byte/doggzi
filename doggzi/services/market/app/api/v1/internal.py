"""Called by services/bundles (service-to-service only) to create a real order for a Christmas
Bundle's accessory leg, so it enters the normal Vendor panel flow. Trusts X-Internal-Token, never
reachable through the gateway. Skips cart/stock-reservation machinery and pricing recompute —
the accessory is already paid for as part of the bundle; this just needs to land a real sub-order.
"""
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ...db import get_db
from ...models import Listing, Order
from ...schemas.market import AddressIn, PetIn
from .admin_internal import internal_only
from .logic import is_sellable
from .orders import finalize_paid

router = APIRouter(prefix="/internal", tags=["internal: bundles"], dependencies=[Depends(internal_only)])


class BundleOrderIn(BaseModel):
    user_id: uuid.UUID
    listing_id: uuid.UUID
    address: AddressIn
    pet: PetIn | None = None


class BundleOrderOut(BaseModel):
    order_id: uuid.UUID
    sub_order_id: uuid.UUID
    status: str


@router.post("/bundle-order", response_model=BundleOrderOut, status_code=status.HTTP_201_CREATED, summary="Create a real order for a bundle's accessory leg")
def bundle_order(body: BundleOrderIn, db: Session = Depends(get_db)) -> BundleOrderOut:
    x = db.get(Listing, body.listing_id)
    if not x or not is_sellable(x):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "That accessory isn't available right now")
    if x.stock_qty < 1:
        raise HTTPException(status.HTTP_409_CONFLICT, "That accessory just ran out")

    lines = [{"listing_id": str(x.id), "sku": x.sku, "name": x.product.name, "qty": 1, "price_paise": x.price_paise, "vendor_id": str(x.vendor_id)}]
    order = Order(user_id=body.user_id, address_json=body.address.model_dump(), total_paise=x.price_paise, status="pending_payment", payment_mode="mock",
                  lines_json=lines, pet_snapshot=body.pet.model_dump() if body.pet else None)
    db.add(order)
    db.flush()
    finalize_paid(db, order)
    db.commit()
    db.refresh(order)
    so = order.sub_orders[0]
    return BundleOrderOut(order_id=order.id, sub_order_id=so.id, status=order.status)
