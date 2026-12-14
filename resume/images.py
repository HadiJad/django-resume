"""Image helpers: server-side thumbnailing for uploaded images."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

from django.core.files.base import ContentFile

try:  # Pillow is a hard dependency, but degrade gracefully when broken.
    from PIL import Image, ImageOps
except ImportError:  # pragma: no cover - only on a broken Pillow install
    Image = None
    ImageOps = None


def resize_upload(uploaded_file, max_size: int = 512) -> ContentFile | None:
    """Return a JPEG ContentFile resized to fit ``max_size``.

    Returns ``None`` when Pillow is unavailable or the file is not an image,
    in which case the original upload is kept.
    """
    if Image is None:
        return None
    try:
        uploaded_file.seek(0)
        data = uploaded_file.read()
        uploaded_file.seek(0)
        with Image.open(BytesIO(data)) as image:
            image = ImageOps.exif_transpose(image)
            if image.mode in {"RGBA", "LA", "P"}:
                background = Image.new("RGB", image.size, (255, 255, 255))
                image = image.convert("RGBA")
                background.paste(image, mask=image.getchannel("A"))
                image = background
            else:
                image = image.convert("RGB")
            image.thumbnail((max_size, max_size), Image.LANCZOS)
            output = BytesIO()
            image.save(output, format="JPEG", quality=86, optimize=True)
            output.seek(0)
            stem = Path(getattr(uploaded_file, "name", "image")).stem or "image"
            name = f"{stem}.jpg"
            return ContentFile(output.read(), name=name)
    except (OSError, ValueError):
        return None
