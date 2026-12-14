"""Form widgets: HandyControl-inspired pickers and file previews."""

from __future__ import annotations

from django import forms
from django.forms.utils import flatatt
from django.utils import timezone
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.utils.translation import gettext_lazy as _
from django.utils.translation import get_language


class PickerInput(forms.Widget):
    """Visible locale input + hidden ISO Gregorian input.

    ``mode`` is ``date``, ``time`` or ``datetime``. JavaScript enhances the
    visible input; the hidden input keeps the database value Gregorian.
    """

    MODE_LABELS = {
        "date": _("Select date"),
        "time": _("Select time"),
        "datetime": _("Select date and time"),
    }
    MODE_ICONS = {"date": "calendar", "time": "clock", "datetime": "calendar"}

    def __init__(self, mode: str = "date", attrs=None):
        self.mode = mode
        super().__init__(attrs)

    def format_value(self, value):
        if value in (None, ""):
            return ""
        if isinstance(value, str):
            return value
        if self.mode == "datetime":
            if timezone.is_aware(value):
                value = timezone.localtime(value)
            return value.strftime("%Y-%m-%dT%H:%M:%S")
        if self.mode == "time":
            return value.strftime("%H:%M:%S")
        return value.strftime("%Y-%m-%d")

    def render(self, name, value, attrs=None, renderer=None):
        attrs = self.build_attrs(self.attrs, attrs or {})
        hidden_id = attrs.get("id") or f"id_{name}"
        visible_id = f"{hidden_id}_visible"
        label = self.MODE_LABELS.get(self.mode, self.MODE_LABELS["date"])
        icon = self.MODE_ICONS.get(self.mode, "calendar")
        extra = ""
        if attrs.get("required"):
            extra = " aria-required=\"true\""
        return format_html(
            '<div class="hc-field" data-picker="{}" data-locale="{}">'
            '<input type="text" class="hc-visible" id="{}" autocomplete="off" '
            'placeholder="{}" aria-label="{}"{}>'
            '<input type="hidden" class="hc-value" name="{}" id="{}" value="{}" data-hc-value>'
            '<button type="button" class="hc-trigger" tabindex="-1" aria-label="{}">'
            '<svg class="icon icon-sm" aria-hidden="true"><use href="#i-{}"/></svg>'
            "</button></div>",
            self.mode,
            get_language() or "en",
            visible_id,
            label,
            label,
            mark_safe(extra),
            name,
            hidden_id,
            self.format_value(value),
            label,
            icon,
        )

    def value_from_datadict(self, data, files, name):
        return data.get(name)
