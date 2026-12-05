"""Master code: a temporary convenience (see CLAUDE.md). Never holds the code itself -- only a
bcrypt hash of it (MASTER_OTP_HASH) and a kill switch (MASTER_OTP_ENABLED)."""
import re

import bcrypt

from .config import get_settings


def _norm(p: str) -> str:
    d = re.sub(r"\D", "", p or "")
    return d[-10:] if len(d) >= 10 else d


def demo_phones() -> set[str]:
    s = get_settings()
    return {_norm(p) for p in s.demo_phones.split(",") if p.strip()}


def is_demo_phone(phone: str) -> bool:
    return _norm(phone) in demo_phones()


def master_otp_active() -> bool:
    s = get_settings()
    return bool(s.master_otp_enabled and s.master_otp_hash)


def verify_master_code(code: str) -> bool:
    s = get_settings()
    if not master_otp_active():
        return False
    try:
        return bcrypt.checkpw((code or "").strip().encode(), s.master_otp_hash.encode())
    except ValueError:
        return False  # malformed hash in config -- never crash the login path over it


def mask_phone(phone: str) -> str:
    d = _norm(phone)
    return f"+91 {d[:2]}xxx xx{d[-3:]}" if len(d) == 10 else "unknown"
