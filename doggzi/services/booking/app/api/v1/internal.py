"""Called by services/bundles (service-to-service only) to create a real booking for a Christmas
Bundle's grooming leg, so it enters the normal Provider dispatch flow. Trusts X-Internal-Token,
never reachable through the gateway. Bypasses the pet-ownership check in public.py:create_booking
(the caller has already taken payment and is trusted), and skips server-side pricing since the
item is already paid for as part of the bundle — the booking shows the catalog price for display only.
"""
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core import dispatch
from ...db import get_db
from ...models import Booking, BookingItem, ServiceItem, Slot
from ...schemas.booking import AddressIn
from .admin_internal import internal_only
from .logic import slot_available

router = APIRouter(prefix="/internal", tags=["internal: bundles"], dependencies=[Depends(internal_only)])


class BundleBookingIn(BaseModel):
    user_id: uuid.UUID
    pet_id: uuid.UUID
    pet_snapshot: dict = Field(description="{name, type, breed}, for display on the provider's job card")
    slot_id: uuid.UUID
    item_slug: str
    address: AddressIn
    customer_phone: str | None = None


class BundleBookingOut(BaseModel):
    booking_id: uuid.UUID
    status: str


@router.post("/bundle-booking", response_model=BundleBookingOut, status_code=status.HTTP_201_CREATED, summary="Create a real booking for a bundle's grooming leg")
def bundle_booking(body: BundleBookingIn, db: Session = Depends(get_db)) -> BundleBookingOut:
    item = db.scalar(select(ServiceItem).where(ServiceItem.slug == body.item_slug, ServiceItem.is_active.is_(True)))
    if not item:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"Unknown service: {body.item_slug}")
    slot = db.scalar(select(Slot).where(Slot.id == body.slot_id).with_for_update())
    if not slot:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Slot not found")
    if not slot_available(slot):
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "That slot is no longer available")
    slot.booked_count += 1

    b = Booking(user_id=body.user_id, pet_id=body.pet_id, slot_id=slot.id, address_json=body.address.model_dump(), status="requested",
                total_paise=item.price_paise or 0, notes="Christmas Bundle", customer_phone=body.customer_phone, pet_snapshot=body.pet_snapshot,
                pay_after_service=False)  # already paid as part of the bundle; the provider doesn't collect again
    db.add(b)
    db.flush()
    db.add(BookingItem(booking_id=b.id, item_id=item.id, price_paise_at_booking=item.price_paise or 0))
    db.flush()
    db.refresh(b)
    dispatch.offer_next(db, b)
    db.commit()
    return BundleBookingOut(booking_id=b.id, status=b.status)
