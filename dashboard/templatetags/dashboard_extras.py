"""Template filters used by dashboard form templates."""

from django import forms
from django import template

register = template.Library()


@register.filter
def widget_kind(bound_field):
    widget = bound_field.field.widget
    if isinstance(widget, forms.CheckboxInput):
        return "checkbox"
    if isinstance(widget, forms.ClearableFileInput):
        return "file"
    if isinstance(widget, forms.Textarea):
        return "textarea"
    return "input"


@register.filter
def file_url(value):
    if not value:
        return ""
    try:
        return value.url
    except (ValueError, AttributeError):
        return ""


@register.filter
def field_full(bound_field):
    kind = widget_kind(bound_field)
    return kind in {"textarea", "file", "checkbox"} or bound_field.name in {"summary_en", "summary_fa"}
