"""Image helpers: standardize uploaded images for the public resume."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

from django.core.files.base import ContentFile

try:  # Pillow is a hard dependency, but degrade gracefully when broken.
    from PIL import Image, ImageOps
except ImportError:  # pragma: no cover - only on a broken Pillow install
    Image = None
    ImageOps = None


def _target_dimensions(target_size) -> tuple[int, int]:
    if isinstance(target_size, int):
        return (target_size, target_size)
    width, height = target_size
    return (int(width), int(height))


def is_standard_image(uploaded_file, target_size=(512, 512)) -> bool:
    """Return True when ``uploaded_file`` is already a JPEG of exact size."""
    if Image is None:
        return False
    target = _target_dimensions(target_size)
    try:
        uploaded_file.seek(0)
        with Image.open(uploaded_file) as image:
            return image.size == target and image.format == "JPEG"
    except (OSError, ValueError):
        return False
    finally:
        try:
            uploaded_file.seek(0)
        except (AttributeError, OSError, ValueError):
            pass


def resize_upload(uploaded_file, target_size=(512, 512)) -> ContentFile | None:
    """Return a JPEG ContentFile cropped/resized to the exact target size.

    The image is EXIF-rotated, transparency is flattened onto white, then
    center-cropped and scaled to cover ``target_size`` so the public templates
    always receive consistent dimensions. Returns ``None`` when Pillow is
    unavailable or the file is not an image, in which case the original upload
    is kept.
    """
    if Image is None:
        return None
    width, height = _target_dimensions(target_size)
    try:
        uploaded_file.seek(0)
        data = uploaded_file.read()
        uploaded_file.seek(0)
        with Image.open(BytesIO(data)) as image:
            image = ImageOps.exif_transpose(image)
            if image.mode in {"RGBA", "LA", "P"} or "transparency" in image.info:
                rgba = image.convert("RGBA")
                background = Image.new("RGB", rgba.size, (255, 255, 255))
                background.paste(rgba, mask=rgba.getchannel("A"))
                image = background
            else:
                image = image.convert("RGB")
            image = ImageOps.fit(
                image,
                (width, height),
                method=Image.LANCZOS,
                centering=(0.5, 0.5),
            )
            output = BytesIO()
            image.save(output, format="JPEG", quality=86, optimize=True)
            output.seek(0)
            stem = Path(getattr(uploaded_file, "name", "image")).stem or "image"
            name = f"{stem}.jpg"
            return ContentFile(output.read(), name=name)
    except (OSError, ValueError):
        return None
