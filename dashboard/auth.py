"""Authentication views with a cache-based login throttle (no extra deps)."""

from __future__ import annotations

import time

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.views import LoginView
from django.core.cache import cache
from django.utils.translation import gettext_lazy as _

from resume.forms import DigitNormalizationMixin
from resume.i18n import client_ip


def _rate_keys(username: str, ip: str | None) -> tuple[str, str]:
    base = f"login:{username.lower()}:{ip or 'unknown'}"
    return f"{base}:failures", f"{base}:lock"


def lock_remaining_seconds(username: str, ip: str | None) -> int:
    """Return the remaining lock time in seconds, or 0 when not locked."""
    _failures_key, lock_key = _rate_keys(username, ip or "")
    expires_at = cache.get(lock_key)
    if not expires_at:
        return 0
    try:
        remaining = int(float(expires_at) - time.time())
    except (TypeError, ValueError):
        return 0
    return max(remaining, 0)


def record_failed_attempt(username: str, ip: str | None) -> None:
    failures_key, lock_key = _rate_keys(username, ip or "")
    try:
        cache.add(failures_key, 0, settings.LOGIN_RATE_LIMIT_SECONDS)
        cache.incr(failures_key)
        failures = cache.get(failures_key, 0)
        if failures >= settings.LOGIN_RATE_LIMIT_ATTEMPTS:
            expires_at = time.time() + settings.LOGIN_RATE_LIMIT_SECONDS
            cache.set(lock_key, expires_at, settings.LOGIN_RATE_LIMIT_SECONDS)
            cache.delete(failures_key)
    except ValueError:  # cache key disappeared between add and incr
        pass


def clear_failed_attempts(username: str, ip: str | None) -> None:
    failures_key, lock_key = _rate_keys(username, ip or "")
    cache.delete(failures_key)
    cache.delete(lock_key)


class LoginForm(DigitNormalizationMixin, AuthenticationForm):
    """Authentication form that accepts Persian digits in the username."""


class RateLimitedLoginView(LoginView):
    template_name = "registration/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def dispatch(self, request, *args, **kwargs):
        self.username_attempt = request.POST.get("username", "").strip()
        self.client_ip = client_ip(request)
        return super().dispatch(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        username = request.POST.get("username", "").strip()
        remaining = lock_remaining_seconds(username, self.client_ip)
        if remaining:
            minutes = max(1, (remaining + 59) // 60)
            form = self.get_form()
            form.add_error(
                None,
                _("Too many failed attempts. Try again in %(minutes)s minutes.")
                % {"minutes": minutes},
            )
            return self.render_to_response(self.get_context_data(form=form))
        return super().post(request, *args, **kwargs)

    def form_invalid(self, form):
        username = self.request.POST.get("username", "").strip()
        if username:
            record_failed_attempt(username, self.client_ip)
            remaining = lock_remaining_seconds(username, self.client_ip)
            if remaining:
                form.add_error(
                    None,
                    _("Too many failed attempts. Try again in %(minutes)s minutes.")
                    % {"minutes": max(1, (remaining + 59) // 60)},
                )
        messages.error(self.request, _("Sign-in failed. Please check your username and password."))
        return super().form_invalid(form)

    def form_valid(self, form):
        clear_failed_attempts(form.cleaned_data.get("username", ""), self.client_ip)
        messages.success(self.request, _("Welcome back."))
        return super().form_valid(form)
