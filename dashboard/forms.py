"""Dashboard forms with locale-aware pickers and digit normalization."""

from __future__ import annotations

from django import forms
from django.contrib.auth.forms import PasswordChangeForm
from django.forms import ClearableFileInput

from dashboard.widgets import PickerInput
from resume.forms import DigitNormalizationMixin
from resume.models import (
    Achievement,
    Capability,
    Certification,
    Education,
    Experience,
    PageSection,
    Profile,
    Project,
    SiteSettings,
    Skill,
    SocialLink,
    Testimonial,
)


class BaseModelForm(DigitNormalizationMixin, forms.ModelForm):
    """Normalize digits and mark image inputs for client-side preview."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, ClearableFileInput):
                widget.attrs.setdefault("data-preview", f"preview_{name}")
            if isinstance(widget, PickerInput):
                widget.attrs.setdefault("aria-label", str(field.label))


class ProfileForm(BaseModelForm):
    class Meta:
        model = Profile
        fields = [
            "photo",
            "full_name",
            "job_title_en",
            "job_title_fa",
            "tagline_en",
            "tagline_fa",
            "summary_en",
            "summary_fa",
            "location_en",
            "location_fa",
            "email",
            "phone",
            "show_phone",
            "telegram_url",
            "github_url",
            "linkedin_url",
            "website_url",
            "availability_open",
            "available_from",
            "willing_remote",
            "willing_relocate",
            "it_years",
            "insurance_years",
            "show_insurance_years",
            "contact_hours_start",
            "contact_hours_end",
            "cv_pdf",
        ]
        widgets = {
            "available_from": PickerInput("datetime"),
            "contact_hours_start": PickerInput("time"),
            "contact_hours_end": PickerInput("time"),
            "summary_en": forms.Textarea(attrs={"rows": 5}),
            "summary_fa": forms.Textarea(attrs={"rows": 5, "dir": "rtl"}),
        }


class CapabilityForm(BaseModelForm):
    class Meta:
        model = Capability
        fields = [
            "title_en",
            "title_fa",
            "description_en",
            "description_fa",
            "icon",
            "image",
            "is_active",
            "order",
        ]
        widgets = {
            "description_en": forms.Textarea(attrs={"rows": 3}),
            "description_fa": forms.Textarea(attrs={"rows": 3, "dir": "rtl"}),
        }


class PageSectionForm(BaseModelForm):
    class Meta:
        model = PageSection
        fields = [
            "key",
            "is_visible",
            "kicker_en",
            "kicker_fa",
            "title_en",
            "title_fa",
            "subtitle_en",
            "subtitle_fa",
        ]
        widgets = {
            "subtitle_en": forms.Textarea(attrs={"rows": 2}),
            "subtitle_fa": forms.Textarea(attrs={"rows": 2, "dir": "rtl"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["key"].disabled = True


class SkillForm(BaseModelForm):
    class Meta:
        model = Skill
        fields = ["name_en", "name_fa", "category", "level", "order", "note_en", "note_fa"]


class ExperienceForm(BaseModelForm):
    class Meta:
        model = Experience
        fields = [
            "company",
            "role_en",
            "role_fa",
            "start_date",
            "end_date",
            "location_en",
            "location_fa",
            "description_en",
            "description_fa",
            "is_current",
            "order",
        ]
        widgets = {
            "start_date": PickerInput("date"),
            "end_date": PickerInput("date"),
            "description_en": forms.Textarea(attrs={"rows": 4}),
            "description_fa": forms.Textarea(attrs={"rows": 4, "dir": "rtl"}),
        }


class AchievementForm(BaseModelForm):
    class Meta:
        model = Achievement
        fields = ["experience", "text_en", "text_fa", "order"]


class ProjectForm(BaseModelForm):
    class Meta:
        model = Project
        fields = [
            "title_en",
            "title_fa",
            "slug",
            "status",
            "summary_en",
            "summary_fa",
            "description_en",
            "description_fa",
            "tech_stack",
            "image",
            "repo_url",
            "live_url",
            "featured",
            "start_date",
            "end_date",
            "order",
        ]
        widgets = {
            "start_date": PickerInput("date"),
            "end_date": PickerInput("date"),
            "description_en": forms.Textarea(attrs={"rows": 5}),
            "description_fa": forms.Textarea(attrs={"rows": 5, "dir": "rtl"}),
        }


class EducationForm(BaseModelForm):
    class Meta:
        model = Education
        fields = [
            "degree_en",
            "degree_fa",
            "field_en",
            "field_fa",
            "institution",
            "start_date",
            "end_date",
            "description_en",
            "description_fa",
            "order",
        ]
        widgets = {
            "start_date": PickerInput("date"),
            "end_date": PickerInput("date"),
            "description_en": forms.Textarea(attrs={"rows": 3}),
            "description_fa": forms.Textarea(attrs={"rows": 3, "dir": "rtl"}),
        }


class CertificationForm(BaseModelForm):
    class Meta:
        model = Certification
        fields = ["name", "issuer", "issue_date", "credential_id", "url", "image", "order"]
        widgets = {"issue_date": PickerInput("date")}


class TestimonialForm(BaseModelForm):
    class Meta:
        model = Testimonial
        fields = ["author", "role_company", "quote_en", "quote_fa", "date", "avatar", "published", "order"]
        widgets = {
            "date": PickerInput("date"),
            "quote_en": forms.Textarea(attrs={"rows": 4}),
            "quote_fa": forms.Textarea(attrs={"rows": 4, "dir": "rtl"}),
        }


class SocialLinkForm(BaseModelForm):
    class Meta:
        model = SocialLink
        fields = ["platform", "url", "icon", "order"]


class SiteSettingsForm(BaseModelForm):
    class Meta:
        model = SiteSettings
        fields = [
            "site_name_en",
            "site_name_fa",
            "meta_description_en",
            "meta_description_fa",
            "og_image",
            "footer_note_en",
            "footer_note_fa",
            "accent_color",
            "default_language",
            "contact_email",
        ]
        widgets = {
            "accent_color": forms.TextInput(attrs={"type": "color", "class": "color-input"}),
        }


class StyledPasswordChangeForm(DigitNormalizationMixin, PasswordChangeForm):
    """Password change with Persian digit normalization."""
