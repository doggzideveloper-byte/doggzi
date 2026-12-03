from datetime import datetime, timezone

from ...models import Bundle, BundleOrder, BundleSubOrder
from ...schemas.bundles import BundleAdminOut, BundleItemOut, BundleOut, OrderOut, SubOrderOut


def aware(d: datetime) -> datetime:
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def bundle_out(b: Bundle) -> BundleOut:
    value = sum(i.value_paise or 0 for i in b.items)
    return BundleOut(
        id=b.id, name=b.name, price_paise=b.price_paise, value_paise=value, end_at=aware(b.end_at),
        items=[BundleItemOut(id=i.id, vertical=i.vertical, label=i.label, qty=i.qty, value_paise=i.value_paise) for i in b.items],  # type: ignore[arg-type]
    )


def bundle_admin_out(b: Bundle) -> BundleAdminOut:
    return BundleAdminOut(**bundle_out(b).model_dump(), start_at=aware(b.start_at), daily_cap=b.daily_cap, active=b.active)


def sub_order_out(so: BundleSubOrder) -> SubOrderOut:
    return SubOrderOut(id=so.id, vertical=so.vertical, status=so.status, note=so.note)  # type: ignore[arg-type]


def order_out(o: BundleOrder) -> OrderOut:
    return OrderOut(id=o.id, bundle_id=o.bundle_id, status=o.status, total_paise=o.total_paise, discount_paise=o.discount_paise,
                    coupon_code=o.coupon_code, created_at=aware(o.created_at), sub_orders=[sub_order_out(s) for s in o.sub_orders])
