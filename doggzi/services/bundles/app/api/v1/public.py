"""One checkout, three linked legs: fresh-food (tracked generically — no kitchen backend exists
anywhere in this repo), grooming (a real booking) and an accessory (a real market order). Payment
runs in mock mode, same as booking/market. A coupon failure blocks order creation; a failed
grooming/accessory fan-out call does NOT (the bundle is already paid — that leg just needs ops
to fix it manually, see the admin endpoints)."""
import uuid
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core import coupons_client, notify
from ...core.booking_client import BookingFailed, create_booking
from ...core.config import get_settings
from ...core.market_client import MarketOrderFailed, create_order as create_market_order
from ...core.security import AuthUser, get_user
from ...core.time import utcnow
from ...db import get_db
from ...models import Bundle, BundleItem, BundleOrder, BundleSubOrder
from ...schemas.bundles import BundleOut, OrderIn, OrderOut
from .logic import aware, bundle_out, order_out

router = APIRouter(tags=["bundles"])
IST = ZoneInfo("Asia/Kolkata")


def _active_bundle(db: Session) -> Bundle | None:
    now = utcnow()
    return db.scalar(select(Bundle).where(Bundle.active.is_(True), Bundle.start_at <= now, Bundle.end_at >= now).order_by(Bundle.created_at.desc()))


@router.get("/active", response_model=BundleOut | None, summary="The currently running bundle, or null if none")
def active(db: Session = Depends(get_db)) -> BundleOut | None:
    b = _active_bundle(db)
    return bundle_out(b) if b else None


def _ist_day_bounds(dt: datetime) -> tuple[datetime, datetime]:
    local = aware(dt).astimezone(IST)
    start = local.replace(hour=0, minute=0, second=0, microsecond=0)
    return start.astimezone(timezone.utc), (start + timedelta(days=1)).astimezone(timezone.utc)


@router.post("/orders", response_model=OrderOut, status_code=status.HTTP_201_CREATED, summary="Price on the server, check the daily cap, create a pending bundle order")
def create_bundle_order(body: OrderIn, user: AuthUser = Depends(get_user), db: Session = Depends(get_db)) -> OrderOut:
    s = get_settings()
    b = _active_bundle(db)
    if not b:
        raise HTTPException(status.HTTP_409_CONFLICT, "No bundle is running right now")

    if b.daily_cap is not None:
        day_start, day_end = _ist_day_bounds(utcnow())
        today_count = len(db.execute(select(BundleOrder.id).where(BundleOrder.bundle_id == b.id, BundleOrder.status != "cancelled", BundleOrder.created_at >= day_start, BundleOrder.created_at < day_end)).all())
        if today_count >= b.daily_cap:
            raise HTTPException(status.HTTP_409_CONFLICT, "Today's Christmas Bundle slots are full — try again tomorrow")

    grooming_items = [i for i in b.items if i.vertical == "grooming"]
    fresh_food_items = [i for i in b.items if i.vertical == "fresh_food"]
    accessory_items = [i for i in b.items if i.vertical == "accessory"]
    if not grooming_items or not fresh_food_items or not accessory_items:
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "This bundle isn't fully configured")
    grooming_item = grooming_items[0]

    if len(accessory_items) == 1:
        accessory_item = accessory_items[0]
    else:
        if not body.accessory_bundle_item_id:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Pick an accessory for this bundle")
        accessory_item = next((i for i in accessory_items if i.id == body.accessory_bundle_item_id), None)
        if not accessory_item:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "That accessory choice isn't part of this bundle")

    total = b.price_paise
    order_id = uuid.uuid4()
    discount = 0
    coupon_code = None
    if body.coupon_code:
        coupon_code = body.coupon_code.strip().upper()
        discount = coupons_client.redeem(coupon_code, total, user.id, f"bundles:{order_id}")
        total -= discount

    order = BundleOrder(id=order_id, user_id=user.id, bundle_id=b.id, address_json=body.address.model_dump(), pet_id=body.pet_id, pet_snapshot=body.pet_snapshot,
                        selections_json={"grooming_slot_id": str(body.grooming_slot_id), "accessory_bundle_item_id": str(accessory_item.id), "customer_phone": body.customer_phone},
                        coupon_code=coupon_code, total_paise=total, discount_paise=discount, status="pending_payment")
    db.add(order)
    db.flush()
    for item in (fresh_food_items[0], grooming_item, accessory_item):
        db.add(BundleSubOrder(bundle_order_id=order.id, vertical=item.vertical, status="pending_payment"))
    db.commit()
    db.refresh(order)
    return order_out(order)


def _owned(db: Session, order_id: uuid.UUID, user: AuthUser) -> BundleOrder:
    o = db.scalar(select(BundleOrder).where(BundleOrder.id == order_id, BundleOrder.user_id == user.id))
    if not o:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Order not found")
    return o


@router.post("/orders/{order_id}/pay/mock", response_model=OrderOut, summary="TEST MODE ONLY: confirm payment, then fan out into the three legs")
def pay_mock(order_id: uuid.UUID, user: AuthUser = Depends(get_user), db: Session = Depends(get_db)) -> OrderOut:
    o = _owned(db, order_id, user)
    if o.status == "paid":
        return order_out(o)
    if o.status != "pending_payment":
        raise HTTPException(status.HTTP_409_CONFLICT, f"Order is {o.status}")
    o.status = "paid"

    bundle = db.get(Bundle, o.bundle_id)
    items_by_id = {i.id: i for i in bundle.items} if bundle else {}
    sel = o.selections_json or {}
    address = o.address_json

    for sub in o.sub_orders:
        if sub.vertical == "fresh_food":
            sub.status = "pending_dispatch"
            notify.send("whatsapp", get_settings().ops_whatsapp, "bundle_fresh_food_leg", {"order_id": str(o.id), "address": address, "pet": o.pet_snapshot})
        elif sub.vertical == "grooming":
            grooming_item = next((i for i in items_by_id.values() if i.vertical == "grooming"), None)
            try:
                if not grooming_item or not grooming_item.ref:
                    raise BookingFailed("bundle has no grooming item configured")
                booking_id = create_booking(o.user_id, o.pet_id, o.pet_snapshot or {}, uuid.UUID(sel["grooming_slot_id"]), grooming_item.ref, address, sel.get("customer_phone"))
                sub.status, sub.ref_booking_id = "created", booking_id
            except (BookingFailed, KeyError, ValueError) as e:
                sub.status, sub.note = "failed", str(e)[:300]
        elif sub.vertical == "accessory":
            accessory_item = items_by_id.get(uuid.UUID(sel["accessory_bundle_item_id"])) if sel.get("accessory_bundle_item_id") else None
            try:
                if not accessory_item or not accessory_item.ref:
                    raise MarketOrderFailed("bundle has no accessory item configured")
                market_order_id, sub_order_id = create_market_order(o.user_id, uuid.UUID(accessory_item.ref), address, o.pet_snapshot)
                sub.status, sub.ref_market_order_id, sub.ref_market_sub_order_id = "created", market_order_id, sub_order_id
            except (MarketOrderFailed, KeyError, ValueError) as e:
                sub.status, sub.note = "failed", str(e)[:300]

    db.commit()
    db.refresh(o)
    return order_out(o)


@router.get("/orders/me", response_model=list[OrderOut])
def my_orders(user: AuthUser = Depends(get_user), db: Session = Depends(get_db)) -> list[OrderOut]:
    rows = db.scalars(select(BundleOrder).where(BundleOrder.user_id == user.id).order_by(BundleOrder.created_at.desc())).all()
    return [order_out(o) for o in rows]
