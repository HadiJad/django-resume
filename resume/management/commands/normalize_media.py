"""Normalize existing uploaded images to the standard dashboard sizes."""

from __future__ import annotations

from django.core.cache import cache
from django.core.management.base import BaseCommand

from resume.images import is_standard_image, resize_upload
from resume.models import (
    Capability,
    Certification,
    Profile,
    Project,
    SiteSettings,
    Testimonial,
)

IMAGE_MODELS = (Profile, Capability, Project, Certification, Testimonial, SiteSettings)


class Command(BaseCommand):
    help = "Normalize existing uploaded images to their standard dashboard sizes."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="List images that would be normalized without changing files.",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        changed = 0
        for model in IMAGE_MODELS:
            for obj in model.objects.all():
                for field_name, target in obj.resize_fields.items():
                    field_file = getattr(obj, field_name)
                    if not field_file:
                        continue
                    if isinstance(target, int):
                        target = (target, target)
                    target = (int(target[0]), int(target[1]))
                    old_name = field_file.name
                    storage = field_file.storage
                    try:
                        with storage.open(old_name, "rb") as source:
                            if is_standard_image(source, target):
                                continue
                        with storage.open(old_name, "rb") as source:
                            resized = resize_upload(source, target)
                    except FileNotFoundError:
                        self.stdout.write(
                            self.style.WARNING(f"Missing file skipped: {old_name}")
                        )
                        continue
                    except OSError:
                        resized = None
                    if resized is None:
                        self.stdout.write(self.style.WARNING(f"Could not process: {old_name}"))
                        continue
                    changed += 1
                    if dry_run:
                        self.stdout.write(
                            f"Would normalize {model.__name__}.{field_name}: "
                            f"{old_name} -> {target[0]}x{target[1]}"
                        )
                        continue
                    new_stored = storage.save(
                        field_file.field.generate_filename(obj, resized.name),
                        resized,
                    )
                    model.objects.filter(pk=obj.pk).update(**{field_name: new_stored})
                    if hasattr(model, "_cache_key"):
                        cache.delete(model._cache_key())
                    if old_name and old_name != new_stored:
                        try:
                            storage.delete(old_name)
                        except OSError:
                            pass
                    self.stdout.write(
                        f"Normalized {model.__name__}.{field_name}: "
                        f"{old_name} -> {new_stored} ({target[0]}x{target[1]})"
                    )
        if changed == 0:
            self.stdout.write("All uploaded images already match the standard sizes.")
        else:
            suffix = " (dry run)" if dry_run else ""
            self.stdout.write(self.style.SUCCESS(f"Normalized {changed} image(s){suffix}."))
