from fastapi import Header, HTTPException, status

from .config import get_settings


def internal_only(x_internal_token: str | None = Header(default=None)) -> None:
    """Service-to-service only. The gateway 404s every /v1/internal/ path, so this is reachable
    only from another container on the compose network that also knows INTERNAL_TOKEN."""
    expected = get_settings().internal_token
    if not expected or x_internal_token != expected:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Internal endpoint")
