"""Small, shared helpers: digits, Jalali dates and locale formatting."""

from __future__ import annotations

from datetime import date, datetime, time

from django.utils import timezone, translation

FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
ARABIC_INDIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
FA_TO_ASCII = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
ARABIC_TO_ASCII = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def to_fa_digits(value) -> str:
    """Convert every ASCII digit in ``value`` to a Persian digit."""
    if value is None:
        return ""
    return str(value).translate(FA_DIGITS)


def normalize_digits(value):
    """Normalize Persian/Arabic-Indic digits to ASCII, preserving other types."""
    if isinstance(value, str):
        return value.translate(FA_TO_ASCII).translate(ARABIC_TO_ASCII)
    return value


def normalize_digits_dict(data):
    """Recursively normalize digits in form data (dict-like)."""
    return {key: normalize_digits(value) for key, value in data.items()}


def localize_number(value, lang: str | None = None) -> str:
    """Return a locale-formatted number: Persian digits for FA."""
    lang = lang or translation.get_language() or "en"
    if value is None:
        return ""
    text = str(value)
    return to_fa_digits(text) if lang.startswith("fa") else text


def _jalali_date(value: date):
    import jdatetime

    return jdatetime.date.fromgregorian(date=value)


def format_date(value, lang: str | None = None) -> str:
    """Format a date as ``YYYY/MM/DD`` in the active calendar."""
    if not value:
        return ""
    lang = lang or translation.get_language() or "en"
    if isinstance(value, datetime):
        value = timezone.localtime(value).date() if timezone.is_aware(value) else value.date()
    if lang.startswith("fa"):
        return to_fa_digits(_jalali_date(value).strftime("%Y/%m/%d"))
    return value.strftime("%Y-%m-%d")


def format_time(value, lang: str | None = None) -> str:
    """Format a time as 24-hour ``HH:MM:SS``."""
    if not value:
        return ""
    lang = lang or translation.get_language() or "en"
    if isinstance(value, datetime):
        value = timezone.localtime(value) if timezone.is_aware(value) else value
        text = value.strftime("%H:%M:%S")
    elif isinstance(value, time):
        text = value.strftime("%H:%M:%S")
    else:
        text = str(value)
    return to_fa_digits(text) if lang.startswith("fa") else text


def format_datetime(value, lang: str | None = None, seconds: bool = False) -> str:
    """Format a datetime as locale date plus 24-hour time."""
    if not value:
        return ""
    lang = lang or translation.get_language() or "en"
    if timezone.is_aware(value):
        value = timezone.localtime(value)
    date_part = format_date(value.date(), lang)
    time_part = format_time(value, lang)
    if not seconds:
        time_part = ":".join(time_part.split(":")[:2])
    return f"{date_part} {time_part}"


def format_month(value, lang: str | None = None) -> str:
    """Format a date as a year/month label for timelines."""
    if not value:
        return ""
    lang = lang or translation.get_language() or "en"
    if lang.startswith("fa"):
        jalali = _jalali_date(value)
        return to_fa_digits(f"{jalali.year}/{jalali.month:02d}")
    return value.strftime("%Y-%m")


def iso_date(value) -> str:
    if not value:
        return ""
    if isinstance(value, datetime):
        return timezone.localtime(value).isoformat() if timezone.is_aware(value) else value.isoformat()
    if isinstance(value, time):
        return value.strftime("%H:%M:%S")
    return value.strftime("%Y-%m-%d")


def iso_datetime(value) -> str:
    if not value:
        return ""
    if timezone.is_aware(value):
        value = timezone.localtime(value)
    return value.strftime("%Y-%m-%dT%H:%M:%S")


def localize(value, lang: str | None = None) -> str:
    """Translate digits in free text for display."""
    lang = lang or translation.get_language() or "en"
    if value is None:
        return ""
    return to_fa_digits(value) if lang.startswith("fa") else str(value)
