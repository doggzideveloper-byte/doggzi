"""No demo data for coupons yet. Kept as a module (not a no-op inline) so the Dockerfile's
`python -m app.seed_demo` step is identical across every service, whether or not SEED_DEMO is set."""
from app.core.config import get_settings


def main() -> None:
    if get_settings().seed_demo:
        print("[seed_demo] coupons: nothing to seed", flush=True)


if __name__ == "__main__":
    main()
