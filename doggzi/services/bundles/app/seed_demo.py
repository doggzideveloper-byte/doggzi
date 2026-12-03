"""No seasonal bundle is seeded automatically — admin creates one through the admin panel
(price, contents, active window, daily cap). This exists only for symmetry with the other
services' Dockerfile entrypoint. Run: python -m app.seed_demo"""
from .core.config import get_settings

if __name__ == "__main__":
    print("seed_demo: nothing to seed" if not get_settings().seed_demo else "seed_demo: SEED_DEMO is on, but bundles has nothing to seed yet")
