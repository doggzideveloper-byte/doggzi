import logging
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core import auth_client, cache, codes, coupons, dispatch, payments_client
from ...core.config import get_settings
from ...core.pets import PetLookup, get_pet_lookup, require_own_pet
from ...core.security import AuthUser, get_user
from ...core.time import utcnow
from ...db import get_db
from ...models import Booking, BookingItem, Provider, ServiceItem, Slot
from ...schemas.booking import BookingCreatedOut, BookingIn, BookingOut, CatalogOut, ItemOut, PaymentOut, SlotOut, VerifyPaymentIn
from .logic import booking_out, ensure_slots, ist_today, item_outs, slot_available, slot_out


def _aware(d: datetime) -> datetime:
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)

router = APIRouter(tags=["booking"])
log = logging.getLogger("booking")


@router.get("/catalog", response_model=CatalogOut, summary="Bookable items for a pet type (cached)")
def catalog(pet_type: Literal["dog", "cat"], db: Session = Depends(get_db)) -> CatalogOut:
    key = f"catalog:v1:{pet_type}"
    hit = cache.get(key)
    if hit is not None:
        return CatalogOut(items=[ItemOut(**i) for i in hit])
    rows = [i for i in db.scalars(select(ServiceItem).where(ServiceItem.is_active.is_(True)).order_by(ServiceItem.sort_order)) if pet_type in (i.pet_types or [])]
    out = item_outs(db, rows)
    cache.set(key, [o.model_dump(mode="json") for o in out], get_settings().catalog_cache_seconds)
    return CatalogOut(items=out)


@router.get("/slots", response_model=list[SlotOut], summary="Slots for an IST date (next 14 days)")
def slots(date_: date = Query(alias="date"), db: Session = Depends(get_db)) -> list[SlotOut]:
    today = ist_today()
    if date_ < today or date_ >= today + timedelta(days=get_settings().booking_window_days):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Pick a date within the next 14 days")
    return [slot_out(s) for s in ensure_slots(db, date_)]


@router.post("/bookings", response_model=BookingCreatedOut, status_code=status.HTTP_201_CREATED, summary="Price on the server, hold the slot; confirmed only once paid")
def create_booking(body: BookingIn, user: AuthUser = Depends(get_user), db: Session = Depends(get_db), pets: PetLookup = Depends(get_pet_lookup)) -> BookingCreatedOut:
    s = get_settings()
    if user.is_guest and not (body.customer_name or "").strip():
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Add your name to book as a guest")
    pet = require_own_pet(pets, body.pet_id, user.id)
    slugs = list(dict.fromkeys(body.item_slugs))
    items = {i.slug: i for i in db.scalars(select(ServiceItem).where(ServiceItem.slug.in_(slugs), ServiceItem.is_active.is_(True)))}
    missing = [s_ for s_ in slugs if s_ not in items]
    if missing:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"Unknown service: {', '.join(missing)}")
    not_bookable = [s_ for s_ in slugs if items[s_].price_mode != "fixed" or items[s_].price_paise is None]
    if not_bookable:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Boarding and pickup are arranged on WhatsApp")
    if body.address.pincode not in get_settings().pincodes:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "We don't come to this pincode yet")

    # Lock the slot row so two requests can't take the last place.
    slot = db.scalar(select(Slot).where(Slot.id == body.slot_id).with_for_update())
    if not slot:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Slot not found")
    if not slot_available(slot):
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "That slot is no longer available")
    slot.booked_count += 1

    total = sum(items[s_].price_paise or 0 for s_ in slugs)  # never trust the client total
    if body.client_total_paise is not None and body.client_total_paise != total:
        log.warning("client total %s differs from server total %s", body.client_total_paise, total)

    discount = 0
    booking_id = uuid.uuid4()
    coupon_code = None
    if body.coupon_code:
        coupon_code = body.coupon_code.strip().upper()
        discount = coupons.redeem(coupon_code, total, user.id, f"booking:{booking_id}")
        total -= discount

    minutes = s.payment_pending_minutes_live if s.payments_mode == "razorpay" else s.payment_pending_minutes
    b = Booking(id=booking_id, user_id=user.id, pet_id=body.pet_id, slot_id=slot.id, address_json=body.address.model_dump(), status="payment_pending", total_paise=total,
                discount_paise=discount, coupon_code=coupon_code, notes=body.notes, customer_phone=user.phone or None,
                customer_name=(body.customer_name or "").strip() or None, customer_email=(body.customer_email or "").strip() or None,
                is_guest=user.is_guest, phone_verified=not user.is_guest, pet_snapshot=pet, pay_after_service=False,
                payment_mode=s.payments_mode, expires_at=utcnow() + timedelta(minutes=minutes))
    db.add(b)
    db.flush()
    for s_ in slugs:
        db.add(BookingItem(booking_id=b.id, item_id=items[s_].id, price_paise_at_booking=items[s_].price_paise or 0))
    db.commit()
    db.refresh(b)
    if s.payments_mode == "mock":
        return BookingCreatedOut(booking=booking_out(b), payment=PaymentOut(mode="mock", amount_paise=total))
    rp = payments_client.create_order(b.id, total, receipt=f"DZBK-{str(b.id)[:30]}")
    b.razorpay_order_id = rp["razorpay_order_id"]
    db.commit()
    return BookingCreatedOut(booking=booking_out(b), payment=PaymentOut(mode="razorpay", amount_paise=total, razorpay_order_id=rp["razorpay_order_id"], razorpay_key_id=rp["key_id"]))


def finalize_paid(db: Session, b: Booking) -> None:
    """Payment captured -> the slot hold becomes a real request, dispatched to a provider."""
    b.status = "requested"
    if b.is_guest:
        b.phone_verified = True  # a captured payment is proof enough; no OTP was ever sent
    auth_client.mark_lead_paid(b.customer_phone, f"booking:{b.id}")
    dispatch.offer_next(db, b)  # first offer goes out right away; OPS queue if nobody fits


def _owned(db: Session, booking_id: uuid.UUID, user: AuthUser, lock: bool = False) -> Booking:
    stmt = select(Booking).where(Booking.id == booking_id, Booking.user_id == user.id)
    b = db.scalar(stmt.with_for_update(of=Booking) if lock else stmt)
    if not b:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Booking not found")
    return b


def _expire(db: Session, b: Booking) -> None:
    b.status = "expired"
    slot = db.scalar(select(Slot).where(Slot.id == b.slot_id).with_for_update())
    if slot:
        slot.booked_count = max(0, slot.booked_count - 1)


@router.post("/bookings/{booking_id}/pay/mock", response_model=BookingOut, summary="TEST MODE ONLY: confirm payment without Razorpay")
def pay_mock(booking_id: uuid.UUID, user: AuthUser = Depends(get_user), db: Session = Depends(get_db)) -> BookingOut:
    s = get_settings()
    if s.payments_mode != "mock":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not available")
    b = _owned(db, booking_id, user, lock=True)
    if b.status == "requested":
        return booking_out(b)
    if b.status != "payment_pending":
        raise HTTPException(status.HTTP_409_CONFLICT, f"Booking is {b.status}")
    if b.expires_at and _aware(b.expires_at) < utcnow():
        _expire(db, b)
        db.commit()
        raise HTTPException(status.HTTP_409_CONFLICT, "This booking timed out. Please try again.")
    finalize_paid(db, b)
    db.commit()
    db.refresh(b)
    return booking_out(b)


@router.post("/bookings/{booking_id}/pay/verify", response_model=BookingOut, summary="Confirm a live Razorpay checkout")
def pay_verify(booking_id: uuid.UUID, body: VerifyPaymentIn, user: AuthUser = Depends(get_user), db: Session = Depends(get_db)) -> BookingOut:
    s = get_settings()
    if s.payments_mode != "razorpay":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not available")
    b = _owned(db, booking_id, user, lock=True)
    if b.status == "requested":
        return booking_out(b)
    if b.status != "payment_pending" or not b.razorpay_order_id:
        raise HTTPException(status.HTTP_409_CONFLICT, f"Booking is {b.status}")
    if b.expires_at and _aware(b.expires_at) < utcnow():
        _expire(db, b)
        db.commit()
        raise HTTPException(status.HTTP_409_CONFLICT, "This booking timed out. Please try again.")
    result = payments_client.verify(b.id, b.razorpay_order_id, body.razorpay_payment_id, body.razorpay_signature)
    if not result.get("ok") or result["amount_paise"] != b.total_paise:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Payment could not be verified")
    finalize_paid(db, b)
    db.commit()
    db.refresh(b)
    return booking_out(b)


@router.get("/bookings/me", response_model=list[BookingOut])
def my_bookings(user: AuthUser = Depends(get_user), db: Session = Depends(get_db)) -> list[BookingOut]:
    rows = db.scalars(select(Booking).where(Booking.user_id == user.id).order_by(Booking.created_at.desc())).unique().all()
    return [booking_out(b) for b in rows]





class CodesOut(BaseModel):
    start: str | None
    end: str | None
    provider_name: str | None


@router.get("/bookings/{booking_id}/codes", response_model=CodesOut, summary="Start/end codes for the customer who owns the booking")
def booking_codes(booking_id: uuid.UUID, user: AuthUser = Depends(get_user), db: Session = Depends(get_db)) -> CodesOut:
    b = db.get(Booking, booking_id)
    if not b or b.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Booking not found")
    if not b.provider_id:
        return CodesOut(start=None, end=None, provider_name=None)
    p = db.get(Provider, b.provider_id)
    return CodesOut(start=codes.code_for(b.id, "start"), end=codes.code_for(b.id, "end"), provider_name=p.name.split(" ")[0] if p else None)
