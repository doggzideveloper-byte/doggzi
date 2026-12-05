import re
import secrets
import uuid
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core import master_otp, ratelimit
from ...core.config import get_settings
from ...core.linking import link_guest_orders
from ...core.security import AuthUser, get_user, hash_code, issue_guest_token, issue_token
from ...core.time import utcnow
from ...db import get_db
from ...models import Lead, MasterOtpAudit, OtpCode, User
from ...notify import OtpSender, get_sender

router = APIRouter(tags=["otp"])
PHONE_RE = re.compile(r"\+91[6-9]\d{9}")


def _norm_phone(v: str) -> str:
    digits = re.sub(r"\D", "", v or "")
    if len(digits) == 10:
        digits = "91" + digits
    p = "+" + digits
    if not PHONE_RE.fullmatch(p):
        raise ValueError("Enter a 10-digit Indian mobile number")
    return p


class OtpRequestIn(BaseModel):
    phone: str
    _p = field_validator("phone")(lambda cls, v: _norm_phone(v))


class OtpRequestOut(BaseModel):
    sent: bool
    expires_in: int
    dev_code: str | None = None


class OtpVerifyIn(BaseModel):
    phone: str
    code: str
    _p = field_validator("phone")(lambda cls, v: _norm_phone(v))

    @field_validator("code")
    @classmethod
    def _code(cls, v: str) -> str:
        if not re.fullmatch(r"\d{6}", v or ""):
            raise ValueError("Enter the 6-digit code")
        return v


class UserOut(BaseModel):
    id: str
    phone: str
    role: str


def _norm_name(v: str) -> str:
    v = (v or "").strip()
    if not (1 <= len(v) <= 80):
        raise ValueError("Enter a name")
    return v


class GuestIn(BaseModel):
    """No OTP: a lightweight, editable identity for guest checkout. The lead_* fields are optional
    context from wherever the contact form was filled in -- missing them just means a thinner lead."""

    name: str
    phone: str
    email: str | None = None
    lead_source: str | None = None  # marketplace|services|fresh_food
    lead_cart_value_paise: int | None = None
    lead_pincode: str | None = None
    lead_step: str | None = None
    _n = field_validator("name")(lambda cls, v: _norm_name(v))
    _p = field_validator("phone")(lambda cls, v: _norm_phone(v))

    @field_validator("email")
    @classmethod
    def _email(cls, v: str | None) -> str | None:
        v = (v or "").strip() or None
        if v and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", v):
            raise ValueError("Enter a valid email")
        return v

    @field_validator("lead_source")
    @classmethod
    def _source(cls, v: str | None) -> str | None:
        if v is not None and v not in ("marketplace", "services", "fresh_food"):
            raise ValueError("Unknown lead source")
        return v


class GuestOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    guest: dict


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


def _client_ip(request: Request) -> str:
    return request.headers.get("x-forwarded-for", request.client.host if request.client else "?").split(",")[0].strip()


def send_code(phone: str, request: Request, db: Session, sender: OtpSender) -> OtpRequestOut:
    """Rate-limit, store a hashed 6-digit code and text it. Shared by the website and console logins.
    Demo phones (DEMO_PHONES), while MASTER_OTP_ENABLED, skip this entirely: no SMS, no Twilio call --
    the master code is their only way in."""
    s = get_settings()
    ip = _client_ip(request)
    if not ratelimit.hit(f"otp:phone:{phone}", s.otp_requests_per_phone, s.otp_rate_window_seconds) or not ratelimit.hit(
        f"otp:ip:{ip}", s.otp_requests_per_ip, s.otp_rate_window_seconds
    ):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many codes requested. Try again in a few minutes.")
    if master_otp.master_otp_active() and master_otp.is_demo_phone(phone):
        return OtpRequestOut(sent=True, expires_in=s.otp_ttl_seconds, dev_code=None)
    code = f"{secrets.randbelow(1_000_000):06d}"
    # Older unused codes for this number stop working.
    for old in db.scalars(select(OtpCode).where(OtpCode.phone == phone, OtpCode.consumed_at.is_(None))):
        old.consumed_at = utcnow()
    db.add(OtpCode(phone=phone, code_hash=hash_code(phone, code), expires_at=utcnow() + timedelta(seconds=s.otp_ttl_seconds)))
    db.commit()
    sender.send(phone, code)
    return OtpRequestOut(sent=True, expires_in=s.otp_ttl_seconds, dev_code=code if s.otp_dev_echo else None)


def consume_code(phone: str, code: str, db: Session, request: Request, app: str) -> None:
    """Check the latest code for this number (max attempts, expiry) and mark it used, or accept the
    master code if MASTER_OTP_ENABLED (rate-limited and audited separately -- see master_otp.py).
    Raises 400 on a wrong/expired code, 423 once the master code has been guessed wrong too many
    times from this number or this IP."""
    s = get_settings()
    code = (code or "").strip()
    ip = _client_ip(request)
    now = utcnow()

    otp = db.scalar(select(OtpCode).where(OtpCode.phone == phone, OtpCode.consumed_at.is_(None)).order_by(OtpCode.created_at.desc()))
    expires = otp.expires_at if otp and otp.expires_at.tzinfo else (otp.expires_at.replace(tzinfo=now.tzinfo) if otp else None)
    otp_live = bool(otp and expires >= now and otp.attempts < s.otp_max_attempts)
    real_match = otp_live and otp.code_hash == hash_code(phone, code)

    master_active = master_otp.master_otp_active()
    master_key_phone, master_key_ip = f"master:wrong:phone:{phone}", f"master:wrong:ip:{ip}"
    master_locked = master_active and (ratelimit.peek(master_key_phone, s.master_otp_max_wrong) or ratelimit.peek(master_key_ip, s.master_otp_max_wrong))

    if real_match:
        otp.consumed_at = now
        db.commit()
        return

    if master_active and not master_locked and master_otp.verify_master_code(code):
        if otp:
            otp.consumed_at = now
        db.add(MasterOtpAudit(phone_masked=master_otp.mask_phone(phone), ip=ip, app=app))
        db.commit()
        return

    if master_active:
        if master_locked:
            raise HTTPException(status.HTTP_423_LOCKED, "Too many wrong codes. Try again in 15 minutes.")
        if not ratelimit.hit(master_key_phone, s.master_otp_max_wrong, s.master_otp_lock_seconds) or not ratelimit.hit(master_key_ip, s.master_otp_max_wrong, s.master_otp_lock_seconds):
            db.commit()
            raise HTTPException(status.HTTP_423_LOCKED, "Too many wrong codes. Try again in 15 minutes.")

    if not otp:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "That code has expired. Ask for a new one.")
    if expires < now or otp.attempts >= s.otp_max_attempts:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "That code has expired. Ask for a new one.")
    otp.attempts += 1
    db.commit()
    left = s.otp_max_attempts - otp.attempts
    raise HTTPException(status.HTTP_400_BAD_REQUEST, f"That code doesn't match. {left} {'try' if left == 1 else 'tries'} left." if left > 0 else "Too many wrong tries. Ask for a new code.")


@router.post("/otp/request", response_model=OtpRequestOut, summary="Text a 6-digit code (rate-limited)")
def request_otp(body: OtpRequestIn, request: Request, db: Session = Depends(get_db), sender: OtpSender = Depends(get_sender)) -> OtpRequestOut:
    return send_code(body.phone, request, db, sender)


@router.post("/otp/verify", response_model=TokenOut, summary="Check the code and return a JWT")
def verify_otp(body: OtpVerifyIn, request: Request, db: Session = Depends(get_db)) -> TokenOut:
    s = get_settings()
    consume_code(body.phone, body.code, db, request, "website")
    user = db.scalar(select(User).where(User.phone == body.phone))
    if not user:
        admins = {_norm_phone(p) for p in s.admin_phones.split(",") if p.strip()}
        user = User(phone=body.phone, role="ADMIN" if body.phone in admins else "USER")
        db.add(user)
    db.commit()
    db.refresh(user)
    link_guest_orders(user.phone, user.id)  # any earlier guest checkouts with this phone are now theirs
    return TokenOut(access_token=issue_token(user.id, user.phone, user.role), user=UserOut(id=str(user.id), phone=user.phone, role=user.role))


def _save_lead(db: Session, body: "GuestIn") -> None:
    """Upsert by phone: a repeat visit always refreshes the identity/context fields. Status only
    moves forward -- a renewed abandoned attempt never downgrades an already-paid lead."""
    if not body.lead_source:
        return
    lead = db.scalar(select(Lead).where(Lead.phone == body.phone))
    if not lead:
        lead = Lead(phone=body.phone, name=body.name, source=body.lead_source, status="abandoned")
        db.add(lead)
    else:
        lead.name = body.name
        if lead.status != "paid":
            lead.status = "abandoned"
    lead.email = body.email or lead.email
    lead.source = body.lead_source
    lead.cart_value_paise = body.lead_cart_value_paise
    lead.pincode = body.lead_pincode
    lead.step = body.lead_step
    db.commit()


@router.post("/guest", response_model=GuestOut, summary="No OTP: a guest identity for checkout")
def guest_token(body: GuestIn, request: Request, db: Session = Depends(get_db)) -> GuestOut:
    """Re-callable any time before paying ("Change number"): each call mints a fresh guest id, so an
    edited phone just becomes a new, unrelated guest identity -- nothing to update in place."""
    s = get_settings()
    ip = _client_ip(request)
    if not ratelimit.hit(f"guest:ip:{ip}", s.guest_requests_per_ip, s.guest_rate_window_seconds):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many attempts. Try again in a few minutes.")
    guest_id = uuid.uuid4()
    _save_lead(db, body)
    return GuestOut(access_token=issue_guest_token(guest_id, body.phone, body.name),
                    guest={"id": str(guest_id), "name": body.name, "phone": body.phone, "email": body.email})


@router.get("/me", response_model=UserOut)
def me(user: AuthUser = Depends(get_user)) -> UserOut:
    return UserOut(id=str(user.id), phone=user.phone, role=user.role)
