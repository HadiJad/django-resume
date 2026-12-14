"""Language middleware: activation, cookie persistence and response headers."""

from __future__ import annotations

from django.conf import settings
from django.utils import translation
from django.utils.cache import patch_vary_headers

from resume.i18n import resolve_language


class LanguageMiddleware:
    """Activate the resolved language for every request.

    The resolution order is implemented in :func:`resume.i18n.resolve_language`.
    The middleware also stores the language in a long-lived cookie so the next
    visit uses the same language without a GeoIP lookup.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        language = resolve_language(request)
        translation.activate(language)
        request.LANGUAGE_CODE = language
        request.LANG = language
        try:
            response = self.get_response(request)
        finally:
            translation.deactivate()

        response["Content-Language"] = language
        patch_vary_headers(response, ("Cookie",))
        if request.COOKIES.get(settings.LANGUAGE_COOKIE_NAME) != language:
            response.set_cookie(
                settings.LANGUAGE_COOKIE_NAME,
                language,
                max_age=settings.LANGUAGE_COOKIE_AGE,
                samesite=settings.LANGUAGE_COOKIE_SAMESITE,
            )
        return response
