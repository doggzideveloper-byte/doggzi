"""Tells auth's lead tracker a checkout converted. Best-effort and fire-and-forget, same as
core.notify.send() -- a captured payment must never be slowed down or blocked by this."""
import logging
import threading

import httpx

from .config import get_settings

log = logging.getLogger("booking.auth_client")


def mark_lead_paid(phone: str | None, order_ref: str) -> None:
    if not phone:
        return
    s = get_settings()
    if not s.auth_url:
        return

    def run() -> None:
        try:
            httpx.post(f"{s.auth_url}/api/auth/v1/internal/leads/mark-paid", json={"phone": phone, "order_ref": order_ref},
                       headers={"X-Internal-Token": s.internal_token}, timeout=5)
        except Exception as e:  # noqa: BLE001
            log.info("mark-lead-paid for %s skipped: %s", order_ref, e)

    threading.Thread(target=run, daemon=True).start()
