"""Template filters for localization, dates and small presentation helpers."""

from __future__ import annotations

import re

from django import template
from django.utils import translation
from django.utils.safestring import mark_safe

from resume import utils

register = template.Library()


def _lang():
    return translation.get_language() or "en"


@register.filter(name="fa_digits")
def fa_digits(value):
    """Always convert digits to Persian (used for explicit FA output)."""
    return utils.to_fa_digits(value)


@register.filter(name="digits")
def digits(value):
    """Convert digits according to the active language."""
    return utils.localize_number(value, _lang())


@register.filter(name="digits_html")
def digits_html(value):
    """Localize ASCII digits inside rendered HTML (help texts, error lists)."""
    text = str(value)
    if _lang() == "fa":
        text = re.sub(r"[0-9]", lambda match: utils.to_fa_digits(match.group(0)), text)
    return mark_safe(text)


@register.filter(name="fdate")
def fdate(value):
    """Locale date: Jalali in FA, ISO in EN."""
    return utils.format_date(value, _lang())


@register.filter(name="ftime")
def ftime(value):
    return utils.format_time(value, _lang())


@register.filter(name="fdatetime")
def fdatetime(value):
    return utils.format_datetime(value, _lang())


@register.filter(name="fdatetime_short")
def fdatetime_short(value):
    return utils.format_datetime(value, _lang(), seconds=False)


@register.filter(name="fmonth")
def fmonth(value):
    return utils.format_month(value, _lang())


@register.filter(name="level_width")
def level_width(value):
    try:
        return int(value) * 20
    except (TypeError, ValueError):
        return 0


@register.filter(name="range5")
def range5(value):
    try:
        return range(1, int(value) + 1)
    except (TypeError, ValueError):
        return range(0)


@register.filter(name="tech_tags")
def tech_tags(value):
    if not value:
        return []
    return [tag.strip() for tag in str(value).split(",") if tag.strip()]


@register.filter(name="pct")
def pct(value, total):
    try:
        return round(float(value) * 100 / float(total))
    except (TypeError, ValueError, ZeroDivisionError):
        return 0


@register.simple_tag(takes_context=True)
def query_replace(context, **kwargs):
    """Return the current query string with some keys replaced.

    Used by language links and pagination so no context is lost.
    """
    request = context.get("request")
    if request is None:
        return ""
    params = request.GET.copy()
    for key, value in kwargs.items():
        if value in (None, ""):
            params.pop(key, None)
        else:
            params[key] = value
    return params.urlencode()
