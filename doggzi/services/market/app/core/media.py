"""Turns raw image bytes (vendor upload, a URL the vendor owns, or an Open Pet Food Facts photo) into
three WebP variants on disk, with EXIF stripped. Nothing here trusts the caller's declared content-type.
"""
import uuid
from io import BytesIO
from pathlib import Path

import httpx
from fastapi import HTTPException, status
from PIL import Image, ImageOps, UnidentifiedImageError

from .config import get_settings

SIZES = (320, 640, 1200)
MAX_BYTES = 8 * 1024 * 1024
FETCH_TIMEOUT = 8.0
ALLOWED_URL_CONTENT_TYPES = ("image/jpeg", "image/png", "image/webp")


def media_root() -> Path:
    return Path(get_settings().media_dir)


def process_and_save(data: bytes, listing_id: uuid.UUID) -> str:
    """Validate real bytes (not just a claimed content-type), strip EXIF, write 320/640/1200px WebP
    variants under <media_dir>/<listing_id>/<image_id>-{size}.webp. Returns the base url path
    (without the -{size}.webp suffix) to store on ListingImage.url."""
    if len(data) > MAX_BYTES:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Upload a photo under 8 MB")
    try:
        img = Image.open(BytesIO(data))
        img.load()  # force a real decode now, not a lazy one that fails later
    except UnidentifiedImageError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "That file isn't a photo we can read") from e
    img = ImageOps.exif_transpose(img)  # bake in rotation, then EXIF is discarded on save (no exif= kwarg below)
    img = img.convert("RGB")

    image_id = uuid.uuid4()
    out_dir = media_root() / str(listing_id)
    out_dir.mkdir(parents=True, exist_ok=True)
    base = f"{image_id}"
    for size in SIZES:
        variant = ImageOps.contain(img, (size, size))
        variant.save(out_dir / f"{base}-{size}.webp", "WEBP", quality=82, method=6)
    return f"/media/{listing_id}/{base}"


def fetch_url(url: str) -> bytes:
    """Vendor pastes a URL they say they own. Fetch with a size cap, content-type allowlist and short timeout."""
    if not url.startswith(("http://", "https://")):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "That doesn't look like a URL")
    try:
        with httpx.stream("GET", url, timeout=FETCH_TIMEOUT, follow_redirects=True) as r:
            ctype = (r.headers.get("content-type") or "").split(";")[0].strip().lower()
            if r.status_code >= 400 or ctype not in ALLOWED_URL_CONTENT_TYPES:
                raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Couldn't fetch a photo from that URL")
            chunks = []
            total = 0
            for chunk in r.iter_bytes():
                total += len(chunk)
                if total > MAX_BYTES:
                    raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "That photo is over 8 MB")
                chunks.append(chunk)
            return b"".join(chunks)
    except httpx.HTTPError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Couldn't reach that URL") from e


def fetch_barcode_image(barcode: str) -> tuple[bytes, str, str] | None:
    """Open Pet Food Facts (open licence). Returns (bytes, licence, attribution) or None if no match/photo."""
    try:
        r = httpx.get(f"https://world.openpetfoodfacts.org/api/v2/product/{barcode}.json", timeout=FETCH_TIMEOUT)
        r.raise_for_status()
        data = r.json()
    except httpx.HTTPError:
        return None
    product = data.get("product") or {}
    image_url = product.get("image_front_url") or product.get("image_url")
    if not image_url or data.get("status") != 1:
        return None
    img_bytes = fetch_url(image_url)
    licence = "Open Database License (ODbL) via Open Pet Food Facts"
    attribution = f"Photo: Open Pet Food Facts contributors — {product.get('product_name') or barcode}"
    return img_bytes, licence, attribution
