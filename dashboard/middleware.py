"""Session security: mandatory login and 15-minute idle auto sign-out."""

from __future__ import annotations

import time
from urllib.parse import quote

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import redirect
from django.utils.translation import gettext as _


class IdleTimeoutMiddleware:
    """Flush the session after ``IDLE_TIMEOUT`` seconds without a request.

    The last activity timestamp lives in the session and is refreshed on every
    authenticated request. ``SESSION_COOKIE_AGE`` mirrors the same value as a
    browser-side backstop.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            timeout = int(getattr(settings, "IDLE_TIMEOUT", 900))
            now = time.time()
            last = request.session.get("_last_activity")
            if last is not None:
                try:
                    elapsed = now - float(last)
                except (TypeError, ValueError):
                    elapsed = 0
                if elapsed > timeout:
                    logout(request)
                    messages.info(request, _("You were signed out due to inactivity."))
                    target = quote(request.get_full_path())
                    return redirect(f"{settings.LOGIN_URL}?next={target}")
            request.session["_last_activity"] = now
        return self.get_response(request)
