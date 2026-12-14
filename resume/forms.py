"""Public-facing forms."""

from __future__ import annotations

from django import forms
from django.utils.translation import gettext_lazy as _

from resume.models import Message
from resume.utils import normalize_digits


class DigitNormalizationMixin:
    """Normalize Persian/Arabic digits before any field validation runs."""

    def full_clean(self):
        try:
            data = self.data.copy()
            for key in list(data.keys()):
                if hasattr(data, "getlist"):
                    data.setlist(key, [normalize_digits(value) for value in data.getlist(key)])
                else:
                    data[key] = normalize_digits(data[key])
            self.data = data
        except Exception:  # immutable or unusual data object
            pass
        super().full_clean()


class ContactForm(DigitNormalizationMixin, forms.ModelForm):
    class Meta:
        model = Message
        fields = ["name", "email", "subject", "body"]
        labels = {
            "name": _("Your name"),
            "email": _("Your email"),
            "subject": _("Subject"),
            "body": _("Message"),
        }
        widgets = {
            "name": forms.TextInput(attrs={"autocomplete": "name", "maxlength": 120}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
            "subject": forms.TextInput(attrs={"maxlength": 200}),
            "body": forms.Textarea(attrs={"rows": 6}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        placeholders = {
            "name": _("Your name"),
            "email": _("name@example.com"),
            "subject": _("What is this about?"),
            "body": _("Write your message here…"),
        }
        for name, field in self.fields.items():
            field.widget.attrs.setdefault("placeholder", placeholders.get(name, ""))
            field.widget.attrs.setdefault("class", "input")

    def clean_body(self):
        body = self.cleaned_data["body"].strip()
        if len(body) < 10:
            raise forms.ValidationError(_("Please write at least 10 characters."))
        return body
