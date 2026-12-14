"""Template context available on every page."""

from __future__ import annotations

import logging

from django.conf import settings
from django.utils import translation
from django.utils.translation import gettext as _

from resume.models import Profile, SiteSettings

logger = logging.getLogger(__name__)


def _js_strings(lang: str) -> dict:
    """Strings consumed by pickers, filters, the clock and the idle dialog."""
    return {
        "lang": lang,
        "dir": "rtl" if lang == "fa" else "ltr",
        "today": _("Today"),
        "clear": _("Clear"),
        "cancel": _("Cancel"),
        "ok": _("OK"),
        "close": _("Close"),
        "selectDate": _("Select date"),
        "selectTime": _("Select time"),
        "prevMonth": _("Previous month"),
        "nextMonth": _("Next month"),
        "hours": _("Hours"),
        "minutes": _("Minutes"),
        "seconds": _("Seconds"),
        "invalidDate": _("Invalid date or time"),
        "filter": _("Filter"),
        "contains": _("Contains"),
        "equals": _("Equals"),
        "startsWith": _("Starts with"),
        "notEquals": _("Not equal"),
        "greaterThan": _("Greater than"),
        "lessThan": _("Less than"),
        "between": _("Between"),
        "from": _("From"),
        "to": _("To"),
        "selectAll": _("Select all"),
        "searchValues": _("Search values"),
        "apply": _("Apply"),
        "activeFilters": _("Active filters"),
        "clearAllFilters": _("Clear all filters"),
        "clearFilter": _("Clear this filter"),
        "showingRows": _("{shown} of {total} rows"),
        "noResults": _("No matching rows"),
        "emptyTable": _("No data yet"),
        "page": _("Page"),
        "of": _("of"),
        "previous": _("Previous"),
        "next": _("Next"),
        "more": _("More"),
        "signoutWarning": _("You will be signed out due to inactivity."),
        "signoutCountdown": _("Signing out in {seconds} seconds."),
        "signoutNow": _("Sign out now"),
        "staySignedIn": _("Stay signed in"),
        "timeLeft": _("Time left"),
        "copy": _("Copy"),
        "copied": _("Copied"),
        "sortAscending": _("Sort ascending"),
        "sortDescending": _("Sort descending"),
        "all": _("All"),
        "none": _("None"),
        "blank": _("Blank"),
        "chooseFile": _("Choose a file"),
        "noFile": _("No file selected"),
        "confirmDelete": _("Are you sure you want to delete this item?"),
        "weekdays": [
            _("Saturday"),
            _("Sunday"),
            _("Monday"),
            _("Tuesday"),
            _("Wednesday"),
            _("Thursday"),
            _("Friday"),
        ],
        "weekdaysShort": [
            _("Sat"),
            _("Sun"),
            _("Mon"),
            _("Tue"),
            _("Wed"),
            _("Thu"),
            _("Fri"),
        ],
        "monthsEn": [
            "January",
            "February",
            "March",
            "April",
            "May",
            "June",
            "July",
            "August",
            "September",
            "October",
            "November",
            "December",
        ],
        "monthsFa": [
            "فروردین",
            "اردیبهشت",
            "خرداد",
            "تیر",
            "مرداد",
            "شهریور",
            "مهر",
            "آبان",
            "آذر",
            "دی",
            "بهمن",
            "اسفند",
        ],
    }


def site_context(request):
    """Expose site settings and language data to every template."""
    lang = getattr(request, "LANG", None) or translation.get_language() or settings.DEFAULT_LANGUAGE
    if lang not in {"fa", "en"}:
        lang = "fa"
    try:
        site = SiteSettings.load()
        profile = Profile.load()
    except Exception as exc:  # database not migrated yet / first boot
        logger.info("Site settings unavailable (%s).", exc)
        site = None
        profile = None
    return {
        "site": site,
        "profile": profile,
        "LANG": lang,
        "IS_FA": lang == "fa",
        "DIR": "rtl" if lang == "fa" else "ltr",
        "SITE_NAME": (
            (site.site_name_fa if lang == "fa" else site.site_name_en) if site else "HadiJad Resume"
        ),
        "idle_timeout": settings.IDLE_TIMEOUT,
        "i18n_strings": _js_strings(lang),
    }
