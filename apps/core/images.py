"""Uploaded photos are re-encoded on the server: WebP, limited size, and no EXIF (which can hold the GPS position of
where the photo was taken). Phase 5 moves this into a background job; the result is the same."""

import io
import uuid

from django.core.files.base import ContentFile
from django.core.files.uploadedfile import UploadedFile
from django.utils.translation import gettext_lazy as _
from PIL import Image, ImageOps, UnidentifiedImageError

from apps.core.errors import DomainError

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
FORMATS = ("JPEG", "PNG", "WEBP")  # a phone's multi-picture JPEG opens as JPEG too
Image.MAX_IMAGE_PIXELS = 40_000_000  # refuse "decompression bombs"


def to_webp(upload: UploadedFile, max_side: int, quality: int = 80) -> ContentFile:
    if upload.size and upload.size > MAX_UPLOAD_BYTES:
        raise DomainError(_("Each photo must be under 10 MB."))
    try:
        upload.seek(0)
        with Image.open(upload, formats=FORMATS) as source:
            source.load()
            image = ImageOps.exif_transpose(source)  # keep the right way up, then drop all metadata
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise DomainError(_("That file is not a photo we can read. Use a JPEG, PNG or WebP image.")) from None
    if image.mode not in ("RGB", "RGBA"):
        image = image.convert("RGBA" if "A" in image.getbands() else "RGB")
    image.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    clean = Image.new(image.mode, image.size)
    clean.paste(image)  # a fresh image carries no EXIF, ICC or XMP data
    out = io.BytesIO()
    clean.save(out, "WEBP", quality=quality, method=4)
    return ContentFile(out.getvalue(), name=f"{uuid.uuid4().hex}.webp")
