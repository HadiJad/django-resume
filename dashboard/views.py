"""Owner dashboard: overview, generic CRUD, inbox and security."""

from __future__ import annotations

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import PasswordChangeView
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST
from django.views.generic.edit import FormView

from dashboard.forms import ProfileForm, SiteSettingsForm, StyledPasswordChangeForm
from dashboard.registry import SPECS, SPECS_BY_SLUG, ModelSpec
from resume.models import (
    Capability,
    Certification,
    Education,
    Experience,
    Message,
    PageSection,
    Profile,
    Project,
    SiteSettings,
    Skill,
    Testimonial,
)
from resume.utils import (
    format_date,
    format_datetime,
    format_time,
    iso_date,
    iso_datetime,
    localize_number,
)


class DashboardView(LoginRequiredMixin):
    """Marker mixin for clarity; generic views below use LoginRequiredMixin."""

    login_url = "/accounts/login/"


def dashboard_context(request, active: str, title, subtitle="") -> dict:
    return {"active": active, "page_title": title, "page_subtitle": subtitle}


# ---------------------------------------------------------------------------
# Overview
# ---------------------------------------------------------------------------


def _content_hints(profile: Profile) -> list[dict]:
    hints: list[dict] = []
    list_urls = {
        "experience": reverse("dash_list", kwargs={"slug": "experience"}),
        "education": reverse("dash_list", kwargs={"slug": "education"}),
        "certifications": reverse("dash_list", kwargs={"slug": "certifications"}),
        "testimonials": reverse("dash_list", kwargs={"slug": "testimonials"}),
        "projects": reverse("dash_list", kwargs={"slug": "projects"}),
        "achievements": reverse("dash_list", kwargs={"slug": "achievements"}),
        "capabilities": reverse("dash_list", kwargs={"slug": "capabilities"}),
        "page-sections": reverse("dash_list", kwargs={"slug": "page-sections"}),
        "profile": reverse("dash_profile"),
    }

    def add(label: str, hint: str, target: str = "profile") -> None:
        hints.append({"label": label, "hint": hint, "url": list_urls[target]})

    if not profile.photo:
        add(_("Profile photo"), _("EDIT: upload a professional photo."))
    if len(profile.full_name.split()) < 2:
        add(_("Full name"), _("EDIT: add the full display name employers should see."))
    if not profile.email:
        add(_("Email"), _("EDIT: add the email address employers should use."))
    if not profile.phone:
        add(_("Phone"), _("EDIT: add a phone number and enable its visibility."))
    if not profile.telegram_url:
        add(_("Telegram"), _("EDIT: add a Telegram profile URL."))
    if not profile.linkedin_url:
        add(_("LinkedIn"), _("EDIT: add a LinkedIn profile URL."))
    if not profile.location_en and not profile.location_fa:
        add(_("Location"), _("EDIT: add your city/country."))
    if not profile.tagline_en and not profile.tagline_fa:
        add(_("Tagline"), _("EDIT: add a one-line personal tagline."))
    if not profile.cv_pdf:
        add(_("CV file"), _("EDIT: upload a PDF CV (the print view is used until then)."))
    if not Capability.objects.exists():
        add(
            _("Capabilities"),
            _("EDIT: add capability cards for the services you provide."),
            "capabilities",
        )
    if not Experience.objects.exclude(start_date=None).exists():
        add(
            _("Experience dates"),
            _("EDIT: year — add start/end dates for each experience."),
            "experience",
        )
    if not Education.objects.exclude(start_date=None, end_date=None).exists():
        add(_("Education years"), _("EDIT: start–end — add the study years."), "education")
    if not Certification.objects.exists():
        add(
            _("Certifications"),
            _("EDIT: add certifications such as MTCNA, AZ-800, RHCSA."),
            "certifications",
        )
    if not Testimonial.objects.exists():
        add(
            _("Testimonials"),
            _("EDIT: add references from colleagues or clients."),
            "testimonials",
        )
    for experience in Experience.objects.all():
        if experience.company.upper().startswith("EDIT:"):
            add(_("Employer name"), experience.company, "experience")
        if not experience.achievements.exists():
            add(
                _("Achievements"),
                _("EDIT: add quantified achievements for this experience."),
                "achievements",
            )
    for project in Project.objects.all():
        if (project.summary_en or "").upper().startswith("EDIT:") or (
            project.description_en or ""
        ).upper().startswith("EDIT:"):
            add(
                _("Project details"),
                project.summary_en or project.description_en,
                "projects",
            )
    return hints


@login_required
def overview(request):
    profile = Profile.load()
    completeness = profile.completeness()
    unread = Message.objects.filter(is_read=False).count()
    counts = {
        "skills": Skill.objects.count(),
        "capabilities": Capability.objects.count(),
        "experience": Experience.objects.count(),
        "projects": Project.objects.count(),
        "messages": Message.objects.count(),
        "unread": unread,
    }
    context = dashboard_context(request, "overview", _("Overview"))
    context.update(
        {
            "profile": profile,
            "completeness": completeness,
            "counts": counts,
            "last_login": request.user.last_login,
            "recent_messages": Message.objects.all()[:5],
            "hints": _content_hints(profile),
        }
    )
    return render(request, "dashboard/overview.html", context)


# ---------------------------------------------------------------------------
# Generic table + CRUD
# ---------------------------------------------------------------------------


def _display_cell(obj, column, lang: str):
    value = column.accessor(obj) if column.accessor else getattr(obj, column.key, None)
    if value is None or value == "":
        return "", ""
    if column.type == "date":
        return format_date(value, lang), iso_date(value)
    if column.type == "time":
        return format_time(value, lang), iso_date(value)
    if column.type == "datetime":
        return format_datetime(value, lang), iso_datetime(value)
    if column.type == "bool":
        return (_("Yes") if value else _("No")), ("1" if value else "0")
    if column.type == "choice":
        display = getattr(obj, f"get_{column.key}_display", None)
        return (str(display()) if display else str(value)), str(value)
    if column.type == "number":
        return localize_number(value, lang), str(value)
    return str(value), str(value)


def _build_table(spec: ModelSpec, queryset, lang: str) -> tuple[list, dict]:
    objects = list(queryset[: spec.limit])
    rows = []
    distinct: dict[str, dict[str, str]] = {
        column.key: {}
        for column in spec.columns
        if column.filterable and column.type in {"text", "choice", "bool"}
    }
    for obj in objects:
        cells = []
        for column in spec.columns:
            text, sort_value = _display_cell(obj, column, lang)
            cells.append(
                {
                    "key": column.key,
                    "text": text,
                    "value": sort_value,
                    "type": column.type,
                }
            )
            if column.key in distinct and len(distinct[column.key]) < 200:
                distinct[column.key].setdefault(sort_value, text)
        row = {
            "pk": obj.pk,
            "cells": cells,
            "edit_url": reverse("dash_edit", kwargs={"slug": spec.slug, "pk": obj.pk}),
            "delete_url": reverse("dash_delete", kwargs={"slug": spec.slug, "pk": obj.pk}),
            "detail_url": (
                reverse(spec.detail_view, kwargs={"pk": obj.pk}) if spec.detail_view else ""
            ),
            "unread": bool(getattr(obj, "is_read", True) is False),
        }
        rows.append(row)

    config = {
        "slug": spec.slug,
        "pageSize": 15,
        "columns": [
            {
                "key": column.key,
                "label": str(column.label),
                "type": column.type,
                "filterable": column.filterable,
                "sortable": column.sortable,
            }
            for column in spec.columns
        ],
        "distinct": {
            key: sorted(
                [{"value": value, "label": label} for value, label in values.items()],
                key=lambda item: item["label"].lower(),
            )
            for key, values in distinct.items()
        },
    }
    return rows, config


@login_required
def model_list(request, slug: str):
    spec = SPECS_BY_SLUG.get(slug)
    if spec is None:
        raise Http404("Unknown table")
    queryset = spec.model.objects.all()
    if spec.slug == "achievements":
        experience_id = request.GET.get("experience")
        if experience_id:
            queryset = queryset.filter(experience_id=experience_id)
    rows, config = _build_table(spec, queryset, request.LANG)
    context = dashboard_context(
        request,
        spec.slug,
        spec.title,
        _("Filter, sort and manage every record."),
    )
    context.update(
        {
            "spec": spec,
            "rows": rows,
            "table_config": config,
            "page_size": config["pageSize"],
            "add_url": reverse("dash_add", kwargs={"slug": spec.slug}) if spec.can_create else "",
            "experience_filter": request.GET.get("experience", ""),
        }
    )
    return render(request, "dashboard/list.html", context)


def _spec_or_404(slug: str) -> ModelSpec:
    spec = SPECS_BY_SLUG.get(slug)
    if spec is None:
        raise Http404("Unknown table")
    return spec


@login_required
def model_create(request, slug: str):
    spec = _spec_or_404(slug)
    if not spec.can_create:
        raise Http404("This table is read-only")
    initial = {}
    if spec.slug == "achievements" and request.GET.get("experience"):
        initial["experience"] = request.GET.get("experience")
    form = spec.form_class(request.POST or None, request.FILES or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, _("Record created."))
        return redirect("dash_list", slug=spec.slug)
    context = dashboard_context(
        request,
        spec.slug,
        _("Add %(name)s") % {"name": spec.singular},
        "",
    )
    context.update({"spec": spec, "form": form, "is_create": True})
    return render(request, "dashboard/form.html", context)


@login_required
def model_edit(request, slug: str, pk: int):
    spec = _spec_or_404(slug)
    obj = get_object_or_404(spec.model, pk=pk)
    if spec.slug == "messages":
        return redirect("dash_message_detail", pk=pk)
    form = spec.form_class(request.POST or None, request.FILES or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, _("Changes saved."))
        return redirect("dash_list", slug=spec.slug)
    context = dashboard_context(
        request,
        spec.slug,
        _("Edit %(name)s") % {"name": spec.singular},
        "",
    )
    context.update({"spec": spec, "form": form, "object": obj, "is_create": False})
    return render(request, "dashboard/form.html", context)


@login_required
@require_POST
def model_delete(request, slug: str, pk: int):
    spec = _spec_or_404(slug)
    if not spec.can_delete:
        raise Http404("This table is read-only")
    obj = get_object_or_404(spec.model, pk=pk)
    obj.delete()
    messages.success(request, _("Record deleted."))
    return redirect("dash_list", slug=spec.slug)


# ---------------------------------------------------------------------------
# Singletons
# ---------------------------------------------------------------------------


@login_required
def profile_edit(request):
    profile = Profile.load()
    form = ProfileForm(request.POST or None, request.FILES or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, _("Profile updated."))
        return redirect("dash_profile")
    context = dashboard_context(request, "profile", _("Profile"))
    context.update({"form": form, "completeness": profile.completeness(), "profile": profile})
    return render(request, "dashboard/form.html", context)


@login_required
def settings_edit(request):
    site = SiteSettings.load()
    form = SiteSettingsForm(request.POST or None, request.FILES or None, instance=site)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, _("Site settings updated."))
        return redirect("dash_settings")
    context = dashboard_context(request, "settings", _("Site settings"))
    context.update({"form": form, "site_settings": site})
    return render(request, "dashboard/form.html", context)


# ---------------------------------------------------------------------------
# Inbox
# ---------------------------------------------------------------------------


@login_required
def message_detail(request, pk: int):
    message = get_object_or_404(Message, pk=pk)
    if not message.is_read:
        message.is_read = True
        message.save(update_fields=["is_read"])
    context = dashboard_context(request, "messages", message.subject, message.email)
    context.update({"message_obj": message})
    return render(request, "dashboard/message_detail.html", context)


@login_required
@require_POST
def message_toggle_read(request, pk: int):
    message = get_object_or_404(Message, pk=pk)
    message.is_read = not message.is_read
    message.save(update_fields=["is_read"])
    messages.success(
        request,
        _("Marked as read.") if message.is_read else _("Marked as unread."),
    )
    next_url = request.POST.get("next", "")
    if next_url and url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return redirect(next_url)
    return redirect("dash_list", slug="messages")


# ---------------------------------------------------------------------------
# Security
# ---------------------------------------------------------------------------


class SecurityView(LoginRequiredMixin, PasswordChangeView):
    template_name = "dashboard/security.html"
    form_class = StyledPasswordChangeForm
    success_url = "/dashboard/security/"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(dashboard_context(self.request, "security", _("Security")))
        context["last_login"] = self.request.user.last_login
        context["login_attempts"] = settings.LOGIN_RATE_LIMIT_ATTEMPTS
        context["login_lock_minutes"] = max(1, settings.LOGIN_RATE_LIMIT_SECONDS // 60)
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, _("Password changed successfully."))
        return response
