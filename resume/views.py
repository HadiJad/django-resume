"""Public resume views: home page, contact form, print CV, SEO endpoints."""

from __future__ import annotations

import json
from collections import OrderedDict
from pathlib import Path

from django.conf import settings

from django.contrib import messages
from django.http import Http404, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from resume.forms import ContactForm
from resume.models import (
    Capability,
    Certification,
    Education,
    Experience,
    Message,
    PageSection,
    Project,
    Profile,
    SiteSettings,
    Skill,
    SocialLink,
    Testimonial,
)

CATEGORY_ICONS = {
    "infrastructure": "server",
    "backend": "code",
    "networking": "network",
    "ai": "sparkles",
    "automation": "zap",
    "tools": "wrench",
}

CATEGORY_ORDER = ["infrastructure", "backend", "networking", "ai", "automation", "tools"]


def _public_text(value: str | None) -> str:
    """Hide EDIT: hints from public output while keeping dashboard hints."""
    if value and value.strip().upper().startswith("EDIT:"):
        return ""
    return value or ""


def _localized(profile: Profile, base: str) -> str:
    from django.utils.translation import get_language

    suffix = "fa" if (get_language() or "en").startswith("fa") else "en"
    return getattr(profile, f"{base}_{suffix}", "") or ""


def _skill_groups(lang: str):
    groups: "OrderedDict[str, dict]" = OrderedDict()
    for key in CATEGORY_ORDER:
        groups[key] = {
            "key": key,
            "label": dict(Skill.Category.choices).get(key, key),
            "icon": CATEGORY_ICONS.get(key, "skills"),
            "skills": [],
        }
    for skill in Skill.objects.all():
        group = groups.setdefault(
            skill.category,
            {
                "key": skill.category,
                "label": skill.get_category_display(),
                "icon": CATEGORY_ICONS.get(skill.category, "skills"),
                "skills": [],
            },
        )
        group["skills"].append(
            {
                "obj": skill,
                "name": skill.name_fa if lang == "fa" else skill.name_en,
                "note": skill.note_fa if lang == "fa" else skill.note_en,
            }
        )
    return [group for group in groups.values() if group["skills"]]


def _default_sections() -> dict[str, dict[str, str]]:
    """Built-in bilingual fallback text for each public section."""
    return {
        "about": {
            "kicker": _("Profile"),
            "title": _("About me"),
            "subtitle": "",
        },
        "capabilities": {
            "kicker": _("Capabilities"),
            "title": _("What I can do"),
            "subtitle": _("Services and capabilities I deliver from infrastructure to production web applications."),
        },
        "skills": {
            "kicker": _("Capabilities"),
            "title": _("Skills matrix"),
            "subtitle": _("Hands-on infrastructure, networking and development skills — rated from 1 to 5."),
        },
        "experience": {
            "kicker": _("Track record"),
            "title": _("Experience"),
            "subtitle": "",
        },
        "projects": {
            "kicker": _("Portfolio"),
            "title": _("Featured projects"),
            "subtitle": "",
        },
        "education": {
            "kicker": _("Credentials"),
            "title": _("Education & certifications"),
            "subtitle": "",
        },
        "testimonials": {
            "kicker": _("References"),
            "title": _("What colleagues say"),
            "subtitle": "",
        },
        "contact": {
            "kicker": _("Contact"),
            "title": _("Let's work together"),
            "subtitle": _("Need someone who can take a server from bare metal to production? Send a message."),
        },
    }


def _page_sections(lang: str) -> dict[str, dict]:
    """Return editable section headings, subtitles and visibility flags."""
    PageSection.ensure_defaults()
    rows = {row.key: row for row in PageSection.objects.all()}
    defaults = _default_sections()
    sections: dict[str, dict] = {}
    for key, fallback in defaults.items():
        obj = rows.get(key)
        entry: dict = {
            "key": key,
            "visible": obj.is_visible if obj else True,
        }
        for field in ("kicker", "title", "subtitle"):
            value = getattr(obj, f"{field}_{lang}", "") if obj else ""
            entry[field] = value.strip() if value and value.strip() else fallback[field]
        sections[key] = entry
    return sections


def _capabilities(lang: str) -> list[Capability]:
    items: list[Capability] = []
    for capability in Capability.objects.filter(is_active=True):
        primary = capability.title_fa if lang == "fa" else capability.title_en
        secondary = capability.title_en if lang == "fa" else capability.title_fa
        capability.public_title = primary or secondary
        primary_desc = (
            capability.description_fa if lang == "fa" else capability.description_en
        )
        secondary_desc = (
            capability.description_en if lang == "fa" else capability.description_fa
        )
        capability.public_description = primary_desc or secondary_desc
        items.append(capability)
    return items


def _seo_context(request, profile: Profile, site: SiteSettings | None, lang: str) -> dict:
    description = ""
    if site:
        description = site.meta_description_fa if lang == "fa" else site.meta_description_en
    if not description:
        summary = profile.summary_fa if lang == "fa" else profile.summary_en
        description = " ".join(summary.split())[:180]
    canonical = request.build_absolute_uri(reverse("home"))
    og_image = None
    if site and site.og_image:
        og_image = request.build_absolute_uri(site.og_image.url)
    elif profile.photo:
        og_image = request.build_absolute_uri(profile.photo.url)

    same_as = [url for url in [profile.github_url, profile.linkedin_url, profile.telegram_url, profile.website_url] if url]
    same_as += [
        link.url
        for link in SocialLink.objects.exclude(url__startswith="mailto:")
        if link.url not in same_as
    ]
    json_ld = {
        "@context": "https://schema.org",
        "@type": "Person",
        "name": profile.full_name,
        "jobTitle": profile.job_title_fa if lang == "fa" else profile.job_title_en,
        "description": description,
        "url": canonical,
        "sameAs": same_as,
        "knowsAbout": [skill.name_fa if lang == "fa" else skill.name_en for skill in Skill.objects.all()],
    }
    if profile.email:
        json_ld["email"] = profile.email
    if profile.phone and profile.show_phone:
        json_ld["telephone"] = profile.phone
    if profile.location_en or profile.location_fa:
        json_ld["address"] = {
            "@type": "PostalAddress",
            "addressLocality": profile.location_fa if lang == "fa" else profile.location_en,
        }
    if og_image:
        json_ld["image"] = og_image
    return {
        "meta_description": description,
        "canonical_url": canonical,
        "og_image": og_image,
        "og_title": f"{profile.full_name} — {profile.job_title_fa if lang == 'fa' else profile.job_title_en}",
        "og_description": description,
        "same_as": same_as,
        "json_ld": json.dumps(json_ld, ensure_ascii=False).replace("<", "\\u003c"),
        "alternate_fa": request.build_absolute_uri(reverse("home")) + "?lang=fa",
        "alternate_en": request.build_absolute_uri(reverse("home")) + "?lang=en",
    }


def home_context(request, contact_form=None) -> dict:
    from django.utils.translation import get_language

    lang = get_language() or "fa"
    profile = Profile.load()
    site = SiteSettings.load()
    experiences = list(
        Experience.objects.prefetch_related("achievements").all()
    )
    for experience in experiences:
        experience.public_achievements = [
            achievement
            for achievement in experience.achievements.all()
            if _public_text(achievement.text_fa if lang == "fa" else achievement.text_en)
        ]
        experience.company_public = _public_text(experience.company)
    projects = list(Project.objects.all())
    for project in projects:
        project.public_summary = _public_text(
            project.summary_fa if lang == "fa" else project.summary_en
        )
        project.public_description = _public_text(
            project.description_fa if lang == "fa" else project.description_en
        )
    stats = [
        {
            "value": f"{profile.years_in_it}+",
            "label": _("Years in IT"),
            "key": "years",
            "always": True,
        },
        {
            "value": Project.objects.count(),
            "label": _("Projects"),
            "key": "projects",
            "always": True,
        },
        {
            "value": Skill.objects.count(),
            "label": _("Skills"),
            "key": "skills",
            "always": True,
        },
    ]
    if profile.show_insurance_years:
        stats.append(
            {
                "value": f"{profile.insurance_years}",
                "label": _("Years of insurance record"),
                "key": "insurance",
                "always": False,
            }
        )
    context = {
        "profile": profile,
        "site": site,
        "experiences": experiences,
        "projects": projects,
        "education": Education.objects.all(),
        "certifications": Certification.objects.all(),
        "testimonials": Testimonial.objects.filter(published=True),
        "social_links": SocialLink.objects.all(),
        "skill_groups": _skill_groups(lang),
        "capabilities": _capabilities(lang),
        "sections": _page_sections(lang),
        "stats": stats,
        "contact_form": contact_form or ContactForm(),
        "current_role": experiences[0] if experiences else None,
    }
    context.update(_seo_context(request, profile, site, lang))
    return context


def home(request):
    return render(request, "public/index.html", home_context(request))


@require_POST
def contact(request):
    form = ContactForm(request.POST)
    if form.is_valid():
        message = form.save(commit=False)
        message.ip = request.META.get("REMOTE_ADDR")
        message.save()
        messages.success(request, _("Thank you! Your message has been delivered."))
        return redirect(reverse("home") + "#contact")
    messages.error(request, _("Please correct the errors below and try again."))
    return render(
        request,
        "public/index.html",
        home_context(request, contact_form=form),
        status=400,
    )


def cv_print(request):
    profile = Profile.load()
    lang = request.LANG
    context = {
        "profile": profile,
        "experiences": [
            {
                "obj": experience,
                "achievements": [
                    achievement for achievement in experience.achievements.all()
                    if _public_text(achievement.text_fa if lang == "fa" else achievement.text_en)
                ],
                "company": _public_text(experience.company),
            }
            for experience in Experience.objects.prefetch_related("achievements")
        ],
        "education": Education.objects.all(),
        "certifications": Certification.objects.all(),
        "skill_groups": _skill_groups(lang),
        "capabilities": _capabilities(lang),
        "projects": Project.objects.all()[:6],
        "social_links": SocialLink.objects.all(),
        "summary": _localized(profile, "summary"),
        "job_title": _localized(profile, "job_title"),
        "location": _localized(profile, "location"),
        "meta_description": "",
    }
    return render(request, "public/cv_print.html", context)


def sitemap(request):
    urls = [
        request.build_absolute_uri(reverse("home")),
        request.build_absolute_uri(reverse("cv_print")),
    ]
    items = "".join(f"<url><loc>{url}</loc></url>" for url in urls)
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"{items}</urlset>"
    )
    return HttpResponse(xml, content_type="application/xml")


def robots(request):
    sitemap_url = request.build_absolute_uri(reverse("sitemap"))
    lines = [
        "User-agent: *",
        "Disallow: /dashboard/",
        "Disallow: /accounts/",
        "Disallow: /admin/",
        f"Sitemap: {sitemap_url}",
        "",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain")


STATIC_ASSET_DIR = Path(settings.BASE_DIR) / "static"


def _static_asset(filename: str, content_type: str, cache_control: str) -> HttpResponse:
    """Serve a fixed file from the static directory with explicit headers."""
    path = STATIC_ASSET_DIR / filename
    if not path.is_file():
        raise Http404("Static asset not found")
    response = HttpResponse(path.read_bytes(), content_type=content_type)
    response["Cache-Control"] = cache_control
    return response


def service_worker(request):
    response = _static_asset(
        "sw.js",
        "application/javascript; charset=utf-8",
        "no-cache, no-store, must-revalidate",
    )
    response["Service-Worker-Allowed"] = "/"
    return response


def webmanifest(request):
    return _static_asset(
        "manifest.webmanifest",
        "application/manifest+json; charset=utf-8",
        "public, max-age=3600",
    )


def offline(request):
    return render(request, "public/offline.html")
