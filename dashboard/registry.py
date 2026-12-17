"""Table configuration for dashboard list pages.

Each list page is described by a :class:`ModelSpec`; the generic views render
sortable, filterable, paginated tables from it without per-model boilerplate.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import time as dt_time
from typing import Callable

from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from dashboard.forms import (
    AchievementForm,
    CapabilityForm,
    CertificationForm,
    EducationForm,
    ExperienceForm,
    PageSectionForm,
    ProjectForm,
    SkillForm,
    SocialLinkForm,
    TestimonialForm,
)
from resume.models import (
    Achievement,
    Capability,
    Certification,
    Education,
    Experience,
    Message,
    PageSection,
    Project,
    Skill,
    SocialLink,
    Testimonial,
)


@dataclass
class Column:
    key: str
    label: object
    type: str = "text"
    filterable: bool = True
    sortable: bool = True
    accessor: Callable | None = None


@dataclass
class ModelSpec:
    slug: str
    model: type
    title: object
    singular: object
    icon: str
    form_class: type | None
    columns: list[Column]
    order_by: tuple = ("-id",)
    search_fields: tuple = ()
    can_create: bool = True
    can_delete: bool = True
    detail_view: str | None = None
    limit: int = 2000
    extra_context: dict = field(default_factory=dict)


def _time_of_day(message: Message) -> dt_time:
    return timezone.localtime(message.created_at).time()


SPECS: list[ModelSpec] = [
    ModelSpec(
        slug="skills",
        model=Skill,
        title=_("Skills"),
        singular=_("Skill"),
        icon="skills",
        form_class=SkillForm,
        order_by=("order", "id"),
        search_fields=("name_en", "name_fa", "note_en", "note_fa"),
        columns=[
            Column("name_en", _("Name (English)")),
            Column("name_fa", _("Name (Persian)")),
            Column("category", _("Category"), "choice"),
            Column("level", _("Level"), "number"),
            Column("order", _("Order"), "number"),
        ],
    ),
    ModelSpec(
        slug="capabilities",
        model=Capability,
        title=_("Capabilities"),
        singular=_("Capability"),
        icon="sparkles",
        form_class=CapabilityForm,
        order_by=("order", "id"),
        search_fields=("title_en", "title_fa", "description_en", "description_fa"),
        columns=[
            Column("title_en", _("Title (English)")),
            Column("title_fa", _("Title (Persian)")),
            Column("icon", _("Icon"), "choice"),
            Column("is_active", _("Visible"), "bool"),
            Column("order", _("Order"), "number"),
        ],
    ),
    ModelSpec(
        slug="experience",
        model=Experience,
        title=_("Experience"),
        singular=_("Experience"),
        icon="briefcase",
        form_class=ExperienceForm,
        order_by=("order", "-start_date", "id"),
        search_fields=("company", "role_en", "role_fa", "description_en"),
        columns=[
            Column("company", _("Company")),
            Column("role_en", _("Role (English)")),
            Column("start_date", _("Start date"), "date"),
            Column("end_date", _("End date"), "date"),
            Column("is_current", _("Current"), "bool"),
            Column("order", _("Order"), "number"),
        ],
    ),
    ModelSpec(
        slug="achievements",
        model=Achievement,
        title=_("Achievements"),
        singular=_("Achievement"),
        icon="award",
        form_class=AchievementForm,
        order_by=("experience", "order", "id"),
        search_fields=("text_en", "text_fa", "experience__company"),
        columns=[
            Column("experience", _("Experience"), "text", accessor=lambda obj: str(obj.experience)),
            Column("text_en", _("Achievement (English)")),
            Column("text_fa", _("Achievement (Persian)")),
            Column("order", _("Order"), "number"),
        ],
    ),
    ModelSpec(
        slug="projects",
        model=Project,
        title=_("Projects"),
        singular=_("Project"),
        icon="projects",
        form_class=ProjectForm,
        order_by=("order", "-start_date", "id"),
        search_fields=("title_en", "title_fa", "summary_en", "tech_stack"),
        columns=[
            Column("title_en", _("Title (English)")),
            Column("title_fa", _("Title (Persian)")),
            Column("status", _("Status"), "choice"),
            Column("featured", _("Featured"), "bool"),
            Column("start_date", _("Start date"), "date"),
            Column("end_date", _("End date"), "date"),
            Column("order", _("Order"), "number"),
        ],
    ),
    ModelSpec(
        slug="education",
        model=Education,
        title=_("Education"),
        singular=_("Education"),
        icon="education",
        form_class=EducationForm,
        order_by=("order", "-end_date", "id"),
        search_fields=("degree_en", "degree_fa", "institution", "field_en", "field_fa"),
        columns=[
            Column("degree_en", _("Degree (English)")),
            Column("degree_fa", _("Degree (Persian)")),
            Column("institution", _("Institution")),
            Column("start_date", _("Start date"), "date"),
            Column("end_date", _("End date"), "date"),
            Column("order", _("Order"), "number"),
        ],
    ),
    ModelSpec(
        slug="certifications",
        model=Certification,
        title=_("Certifications"),
        singular=_("Certification"),
        icon="award",
        form_class=CertificationForm,
        order_by=("order", "-issue_date", "id"),
        search_fields=("name", "issuer", "credential_id"),
        columns=[
            Column("name", _("Name")),
            Column("issuer", _("Issuer")),
            Column("issue_date", _("Issue date"), "date"),
            Column("credential_id", _("Credential ID")),
            Column("order", _("Order"), "number"),
        ],
    ),
    ModelSpec(
        slug="testimonials",
        model=Testimonial,
        title=_("Testimonials"),
        singular=_("Testimonial"),
        icon="quote",
        form_class=TestimonialForm,
        order_by=("order", "-date", "id"),
        search_fields=("author", "role_company", "quote_en", "quote_fa"),
        columns=[
            Column("author", _("Author")),
            Column("role_company", _("Role and company")),
            Column("date", _("Date"), "date"),
            Column("published", _("Published"), "bool"),
            Column("order", _("Order"), "number"),
        ],
    ),
    ModelSpec(
        slug="social-links",
        model=SocialLink,
        title=_("Social links"),
        singular=_("Social link"),
        icon="link",
        form_class=SocialLinkForm,
        order_by=("order", "id"),
        search_fields=("platform", "url"),
        columns=[
            Column("platform", _("Platform")),
            Column("url", _("URL")),
            Column("icon", _("Icon"), "choice"),
            Column("order", _("Order"), "number"),
        ],
    ),
    ModelSpec(
        slug="page-sections",
        model=PageSection,
        title=_("Page sections"),
        singular=_("Page section"),
        icon="edit",
        form_class=PageSectionForm,
        can_create=False,
        can_delete=False,
        order_by=("id",),
        search_fields=("key", "title_en", "title_fa", "subtitle_en", "subtitle_fa"),
        columns=[
            Column("key", _("Section"), "choice"),
            Column("title_en", _("Heading (English)")),
            Column("title_fa", _("Heading (Persian)")),
            Column("is_visible", _("Visible"), "bool"),
        ],
    ),
    ModelSpec(
        slug="messages",
        model=Message,
        title=_("Messages"),
        singular=_("Message"),
        icon="inbox",
        form_class=None,
        can_create=False,
        can_delete=True,
        detail_view="dash_message_detail",
        order_by=("-created_at", "-id"),
        search_fields=("subject", "name", "email", "body"),
        columns=[
            Column("subject", _("Subject")),
            Column("name", _("Name")),
            Column("email", _("Email")),
            Column("created_at", _("Received"), "datetime"),
            Column("time_of_day", _("Time of day"), "time", accessor=_time_of_day),
            Column("is_read", _("Read"), "bool"),
        ],
    ),
]

SPECS_BY_SLUG = {spec.slug: spec for spec in SPECS}
