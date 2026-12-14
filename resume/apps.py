"""App configuration for the resume app."""

from django.apps import AppConfig
from django.db.backends.signals import connection_created


def enable_sqlite_wal(sender, connection, **kwargs):
    """Enable WAL mode for SQLite connections (better concurrent reads)."""
    if connection.vendor != "sqlite":
        return
    try:
        with connection.cursor() as cursor:
            cursor.execute("PRAGMA journal_mode=WAL;")
            cursor.execute("PRAGMA synchronous=NORMAL;")
    except Exception:  # pragma: no cover - never block startup on a pragma
        pass


class ResumeConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "resume"
    verbose_name = "Resume"

    def ready(self):
        connection_created.connect(enable_sqlite_wal, dispatch_uid="resume.sqlite_wal")
