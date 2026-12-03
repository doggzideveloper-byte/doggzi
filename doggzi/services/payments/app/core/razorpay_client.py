"""Thin wrapper around the Razorpay SDK. RAZORPAY_MODE=mock (default, local/tests) never calls Razorpay:
it fakes a deterministic order/payment so the rest of the checkout flow can be exercised without live keys.
RAZORPAY_MODE=live is the real thing -- set once RAZORPAY_KEY_ID / RAZORPAY_KEY_SECRET are in the server .env.
"""
import hashlib
import hmac
import uuid

from .config import get_settings


class RazorpayError(Exception):
    pass


def _client():
    import razorpay

    s = get_settings()
    return razorpay.Client(auth=(s.razorpay_key_id, s.razorpay_key_secret))


def create_order(amount_paise: int, receipt: str, notes: dict) -> dict:
    s = get_settings()
    if s.razorpay_mode != "live":
        return {"id": f"order_mock_{uuid.uuid4().hex[:14]}", "amount": amount_paise, "currency": "INR", "status": "created"}
    try:
        return _client().order.create({"amount": amount_paise, "currency": "INR", "receipt": receipt, "notes": notes, "payment_capture": 1})
    except Exception as e:  # Razorpay SDK raises its own error types; callers only need "it failed"
        raise RazorpayError(str(e)) from e


def verify_payment_signature(razorpay_order_id: str, razorpay_payment_id: str, razorpay_signature: str) -> bool:
    s = get_settings()
    if s.razorpay_mode != "live":
        return razorpay_signature == f"mock_sig_{razorpay_order_id}_{razorpay_payment_id}"
    body = f"{razorpay_order_id}|{razorpay_payment_id}"
    expected = hmac.new(s.razorpay_key_secret.encode(), body.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, razorpay_signature)


def fetch_payment(razorpay_payment_id: str) -> dict:
    s = get_settings()
    if s.razorpay_mode != "live":
        return {"id": razorpay_payment_id, "status": "captured", "method": "mock", "amount": None}
    try:
        return _client().payment.fetch(razorpay_payment_id)
    except Exception as e:
        raise RazorpayError(str(e)) from e


def refund_payment(razorpay_payment_id: str, amount_paise: int, notes: dict) -> dict:
    s = get_settings()
    if s.razorpay_mode != "live":
        return {"id": f"rfnd_mock_{uuid.uuid4().hex[:14]}", "amount": amount_paise, "status": "processed"}
    try:
        return _client().payment.refund(razorpay_payment_id, {"amount": amount_paise, "notes": notes})
    except Exception as e:
        raise RazorpayError(str(e)) from e


def create_payment_link(amount_paise: int, description: str, customer: dict, expire_by: int, notes: dict) -> dict:
    """`customer` is {name?, contact?, email?}; `expire_by` is a unix timestamp."""
    s = get_settings()
    if s.razorpay_mode != "live":
        link_id = f"plink_mock_{uuid.uuid4().hex[:14]}"
        return {"id": link_id, "short_url": f"https://rzp.io/i/mock-{link_id[-8:]}", "status": "created"}
    try:
        return _client().payment_link.create({"amount": amount_paise, "currency": "INR", "description": description, "customer": customer,
                                               "notify": {"sms": bool(customer.get("contact")), "email": bool(customer.get("email"))},
                                               "reminder_enable": True, "expire_by": expire_by, "notes": notes})
    except Exception as e:
        raise RazorpayError(str(e)) from e


def cancel_payment_link(razorpay_payment_link_id: str) -> dict:
    s = get_settings()
    if s.razorpay_mode != "live":
        return {"id": razorpay_payment_link_id, "status": "cancelled"}
    try:
        return _client().payment_link.cancel(razorpay_payment_link_id)
    except Exception as e:
        raise RazorpayError(str(e)) from e


def verify_webhook_signature(raw_body: bytes, signature: str) -> bool:
    s = get_settings()
    if not s.razorpay_webhook_secret:
        return False
    expected = hmac.new(s.razorpay_webhook_secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature or "")
