"""Root URL configuration."""

import re

from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve as static_serve


def media_file(request, path):
    """Serve uploaded media in all modes (Gunicorn/WhiteNoise does not)."""
    return static_serve(request, path, document_root=settings.MEDIA_ROOT)


urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("dashboard.auth_urls")),
    path("dashboard/", include("dashboard.urls")),
    path("", include("resume.urls")),
]

media_prefix = settings.MEDIA_URL.lstrip("/")
if media_prefix:
    urlpatterns += [
        re_path(rf"^{re.escape(media_prefix)}(?P<path>.*)$", media_file),
    ]
