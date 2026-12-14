"""Language resolution: query, cookie, GeoIP, private networks, env default."""

from __future__ import annotations

import ipaddress
import logging
from pathlib import Path

from django.conf import settings

logger = logging.getLogger(__name__)

VALID_LANGUAGES = {"fa", "en"}
_country_reader = None
_country_reader_path = None


def is_private_ip(ip: str | None) -> bool:
    if not ip:
        return False
    try:
        address = ipaddress.ip_address(ip)
    except ValueError:
        return False
    if address.version == 6 and address.ipv4_mapped:
        address = address.ipv4_mapped
    return bool(
        address.is_private
        or address.is_loopback
        or address.is_link_local
        or address.is_reserved
        or address.is_unspecified
    )


def client_ip(request) -> str | None:
    """Return the best-effort client address, honoring proxy headers optionally."""
    if getattr(settings, "TRUST_PROXY_HEADERS", False):
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def _open_country_db():
    global _country_reader, _country_reader_path
    path = getattr(settings, "GEOIP_DB", "")
    if not path:
        return None
    path = str(Path(path))
    if _country_reader is not None and _country_reader_path == path:
        return _country_reader
    try:
        import maxminddb

        _country_reader = maxminddb.open_database(path)
        _country_reader_path = path
        return _country_reader
    except Exception as exc:  # missing file / bad database / missing dependency
        logger.info("GeoIP database unavailable (%s); falling back to rules.", exc)
        return None


def country_code_for_ip(ip: str | None) -> str | None:
    """Look up an ISO country code without ever raising."""
    if not ip or is_private_ip(ip):
        return None
    reader = _open_country_db()
    if reader is None:
        return None
    try:
        record = reader.get(ip)
        if not record:
            return None
        country = record.get("country") or {}
        code = country.get("iso_code")
        if not code:
            country = record.get("registered_country") or {}
            code = country.get("iso_code")
        return code.upper() if code else None
    except Exception:  # invalid address, truncated db, etc.
        return None


def language_for_country(code: str | None) -> str | None:
    if not code:
        return None
    return "fa" if code.upper() == "IR" else "en"


def forced_site_language() -> str | None:
    """Return the SiteSettings override when it is fa/en, never raising."""
    if not settings.configured:
        return None
    try:
        from resume.models import SiteSettings

        value = SiteSettings.load().default_language
        return value if value in VALID_LANGUAGES else None
    except Exception:
        return None


def resolve_language(request) -> str:
    """Resolve the active language using the required precedence chain."""
    param = request.GET.get("lang", "").strip().lower()
    if param in VALID_LANGUAGES:
        return param

    cookie = request.COOKIES.get(settings.LANGUAGE_COOKIE_NAME, "").strip().lower()
    if cookie in VALID_LANGUAGES:
        return cookie

    forced = forced_site_language()
    if forced:
        return forced

    ip = client_ip(request)
    country = country_code_for_ip(ip)
    country_language = language_for_country(country)
    if country_language:
        return country_language

    if is_private_ip(ip):
        return "fa"

    default = getattr(settings, "DEFAULT_LANGUAGE", "fa")
    return default if default in VALID_LANGUAGES else "fa"
