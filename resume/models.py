"""Content models for the public resume and the owner dashboard."""

from __future__ import annotations

from io import BytesIO

from django.core.cache import cache
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _

from resume.images import resize_upload


class SingletonModel(models.Model):
    """Base class for one-row configuration models."""

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)
        cache.delete(self._cache_key())

    @classmethod
    def _cache_key(cls) -> str:
        return f"{cls._meta.app_label}.{cls._meta.model_name}.singleton"

    @classmethod
    def load(cls):
        cached = cache.get(cls._cache_key())
        if cached is None:
            cached, _created = cls.objects.get_or_create(pk=1)
            cache.set(cls._cache_key(), cached, 300)
        return cached


class ImageResizeMixin:
    """Crop and resize newly uploaded images to standard dimensions."""

    resize_fields: dict[str, tuple[int, int] | int] = {}

    def save(self, *args, **kwargs):
        for field_name, target_size in self.resize_fields.items():
            field_file = getattr(self, field_name)
            if field_file and getattr(field_file, "_committed", True) is False:
                if isinstance(target_size, int):
                    target_size = (target_size, target_size)
                resized = resize_upload(field_file, target_size)
                if resized is not None:
                    setattr(self, field_name, resized)
        super().save(*args, **kwargs)


class Profile(ImageResizeMixin, SingletonModel):
    """The owner's headline profile. Exactly one row is used."""

    resize_fields = {"photo": (512, 512)}

    photo = models.ImageField(
        _("Photo"),
        upload_to="profile/",
        blank=True,
        help_text=_(
            "Any image is center-cropped and converted automatically to a 512 × 512 px "
            "square JPEG. Best: a clear headshot at 800 × 800 px or larger."
        ),
    )
    full_name = models.CharField(_("Full name"), max_length=120)
    job_title_en = models.CharField(_("Job title (English)"), max_length=160)
    job_title_fa = models.CharField(_("Job title (Persian)"), max_length=160)
    tagline_en = models.CharField(_("Tagline (English)"), max_length=200, blank=True)
    tagline_fa = models.CharField(_("Tagline (Persian)"), max_length=200, blank=True)
    summary_en = models.TextField(_("Summary (English)"))
    summary_fa = models.TextField(_("Summary (Persian)"))

    location_en = models.CharField(_("Location (English)"), max_length=120, blank=True)
    location_fa = models.CharField(_("Location (Persian)"), max_length=120, blank=True)
    email = models.EmailField(_("Email"), blank=True)
    phone = models.CharField(_("Phone"), max_length=40, blank=True)
    show_phone = models.BooleanField(_("Show phone number"), default=False)

    telegram_url = models.URLField(_("Telegram URL"), blank=True)
    github_url = models.URLField(_("GitHub URL"), blank=True)
    linkedin_url = models.URLField(_("LinkedIn URL"), blank=True)
    website_url = models.URLField(_("Website URL"), blank=True)

    availability_open = models.BooleanField(_("Open to work badge"), default=True)
    available_from = models.DateTimeField(_("Available from"), blank=True, null=True)
    willing_remote = models.BooleanField(_("Open to remote work"), default=True)
    willing_relocate = models.BooleanField(_("Willing to relocate"), default=False)

    it_years = models.PositiveSmallIntegerField(
        _("Years in IT"),
        default=8,
        validators=[MinValueValidator(0), MaxValueValidator(60)],
        help_text=_("Used for the headline 'years in IT' statistic."),
    )
    insurance_years = models.PositiveSmallIntegerField(
        _("Insurance record (years)"),
        default=12,
        validators=[MinValueValidator(0), MaxValueValidator(60)],
        help_text=_("Private by default; shown only when the toggle is on."),
    )
    show_insurance_years = models.BooleanField(_("Show insurance record"), default=False)

    contact_hours_start = models.TimeField(_("Contact hours from"), blank=True, null=True)
    contact_hours_end = models.TimeField(_("Contact hours to"), blank=True, null=True)

    cv_pdf = models.FileField(_("CV (PDF)"), upload_to="cv/", blank=True)

    updated_at = models.DateTimeField(_("Updated at"), auto_now=True)

    class Meta:
        verbose_name = _("Profile")
        verbose_name_plural = _("Profile")

    def __str__(self) -> str:
        return self.full_name

    @property
    def initials(self) -> str:
        parts = [part for part in self.full_name.split() if part]
        if not parts:
            return "H"
        if len(parts) == 1:
            return parts[0][:2].upper()
        return f"{parts[0][0]}{parts[-1][0]}".upper()

    @property
    def years_in_it(self) -> int:
        """Use the earliest experience start when it is earlier than the field."""
        earliest = (
            Experience.objects.exclude(start_date=None)
            .order_by("start_date")
            .values_list("start_date", flat=True)
            .first()
        )
        years = self.it_years
        if earliest:
            years = max(years, timezone.localdate().year - earliest.year)
        return years

    def completeness(self) -> dict:
        """Return the conversion-critical completeness checklist."""
        skills = Skill.objects.count()
        experience_ok = Experience.objects.filter(achievements__isnull=False).exists()
        checks = [
            ("photo", _("Profile photo"), bool(self.photo)),
            ("summary", _("Professional summary"), bool(self.summary_en or self.summary_fa)),
            ("skills", _("At least three skills"), skills >= 3),
            ("experience", _("Experience with achievements"), experience_ok),
            ("project", _("At least one project"), Project.objects.exists()),
            ("github", _("GitHub link"), bool(self.github_url)),
            ("contact", _("Email or phone"), bool(self.email or self.phone)),
        ]
        done = sum(1 for _key, _label, ok in checks if ok)
        percent = round(done * 100 / len(checks))
        return {"checks": checks, "done": done, "total": len(checks), "percent": percent}


class Capability(ImageResizeMixin, models.Model):
    """A service / capability card shown on the public resume."""

    ICON_CHOICES = [
        ("server", _("Infrastructure")),
        ("network", _("Networking")),
        ("code", _("Web development")),
        ("sparkles", _("AI / RAG")),
        ("zap", _("Automation")),
        ("wrench", _("Tools")),
        ("shield", _("Security")),
        ("database", _("Database")),
        ("globe", _("Web / Cloud")),
        ("skills", _("General")),
    ]

    resize_fields = {"image": (800, 450)}

    title_en = models.CharField(_("Title (English)"), max_length=160)
    title_fa = models.CharField(_("Title (Persian)"), max_length=160)
    description_en = models.TextField(_("Description (English)"), blank=True)
    description_fa = models.TextField(_("Description (Persian)"), blank=True)
    icon = models.CharField(_("Icon"), max_length=20, choices=ICON_CHOICES, default="server")
    image = models.ImageField(
        _("Image"),
        upload_to="capabilities/",
        blank=True,
        help_text=_(
            "Any image is center-cropped and converted automatically to an 800 × 450 px "
            "(16:9) JPEG. Best: a landscape image at 1200 × 675 px or larger."
        ),
    )
    is_active = models.BooleanField(_("Visible"), default=True)
    order = models.PositiveIntegerField(_("Order"), default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = _("Capability")
        verbose_name_plural = _("Capabilities")

    def __str__(self) -> str:
        return self.title_en


class PageSection(models.Model):
    """Editable heading, subtitle and visibility for each public section."""

    class Key(models.TextChoices):
        ABOUT = "about", _("About")
        CAPABILITIES = "capabilities", _("Capabilities")
        SKILLS = "skills", _("Skills")
        EXPERIENCE = "experience", _("Experience")
        PROJECTS = "projects", _("Projects")
        EDUCATION = "education", _("Education & certifications")
        TESTIMONIALS = "testimonials", _("Testimonials")
        CONTACT = "contact", _("Contact")

    key = models.CharField(_("Section"), max_length=32, unique=True, choices=Key.choices)
    is_visible = models.BooleanField(_("Visible"), default=True)
    kicker_en = models.CharField(
        _("Kicker (English)"), max_length=120, blank=True,
        help_text=_("Small label above the heading. Leave blank to use the default."),
    )
    kicker_fa = models.CharField(_("Kicker (Persian)"), max_length=120, blank=True)
    title_en = models.CharField(
        _("Heading (English)"), max_length=160, blank=True,
        help_text=_("Leave blank to use the default heading."),
    )
    title_fa = models.CharField(_("Heading (Persian)"), max_length=160, blank=True)
    subtitle_en = models.TextField(
        _("Subtitle (English)"), blank=True,
        help_text=_("Optional text below the heading. Leave blank to use the default."),
    )
    subtitle_fa = models.TextField(_("Subtitle (Persian)"), blank=True)

    class Meta:
        ordering = ["id"]
        verbose_name = _("Page section")
        verbose_name_plural = _("Page sections")

    def __str__(self) -> str:
        return self.get_key_display()

    @classmethod
    def ensure_defaults(cls) -> None:
        existing = set(cls.objects.values_list("key", flat=True))
        missing = [key for key in cls.Key.values if key not in existing]
        if missing:
            cls.objects.bulk_create([cls(key=key) for key in missing])


class Skill(models.Model):
    class Category(models.TextChoices):
        INFRASTRUCTURE = "infrastructure", _("Infrastructure")
        BACKEND = "backend", _("Backend")
        NETWORKING = "networking", _("Networking")
        AI = "ai", _("AI")
        AUTOMATION = "automation", _("Automation")
        TOOLS = "tools", _("Tools")

    name_en = models.CharField(_("Name (English)"), max_length=120)
    name_fa = models.CharField(_("Name (Persian)"), max_length=120)
    category = models.CharField(
        _("Category"), max_length=20, choices=Category.choices, default=Category.INFRASTRUCTURE
    )
    level = models.PositiveSmallIntegerField(
        _("Level"),
        default=3,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text=_("1 (basic) to 5 (expert)"),
    )
    order = models.PositiveIntegerField(_("Order"), default=0)
    note_en = models.CharField(_("Note (English)"), max_length=200, blank=True)
    note_fa = models.CharField(_("Note (Persian)"), max_length=200, blank=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = _("Skill")
        verbose_name_plural = _("Skills")

    def __str__(self) -> str:
        return self.name_en


class Experience(ImageResizeMixin, models.Model):
    company = models.CharField(_("Company"), max_length=160)
    role_en = models.CharField(_("Role (English)"), max_length=160)
    role_fa = models.CharField(_("Role (Persian)"), max_length=160)
    start_date = models.DateField(_("Start date"), blank=True, null=True)
    end_date = models.DateField(_("End date"), blank=True, null=True)
    location_en = models.CharField(_("Location (English)"), max_length=120, blank=True)
    location_fa = models.CharField(_("Location (Persian)"), max_length=120, blank=True)
    description_en = models.TextField(_("Description (English)"), blank=True)
    description_fa = models.TextField(_("Description (Persian)"), blank=True)
    is_current = models.BooleanField(_("Current role"), default=False)
    order = models.PositiveIntegerField(_("Order"), default=0)

    class Meta:
        ordering = ["order", "-start_date", "id"]
        verbose_name = _("Experience")
        verbose_name_plural = _("Experience")

    def __str__(self) -> str:
        return f"{self.role_en} — {self.company}"


class Achievement(models.Model):
    experience = models.ForeignKey(
        Experience, on_delete=models.CASCADE, related_name="achievements"
    )
    text_en = models.CharField(_("Achievement (English)"), max_length=300)
    text_fa = models.CharField(_("Achievement (Persian)"), max_length=300)
    order = models.PositiveIntegerField(_("Order"), default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = _("Achievement")
        verbose_name_plural = _("Achievements")

    def __str__(self) -> str:
        return self.text_en


class Project(ImageResizeMixin, models.Model):
    class Status(models.TextChoices):
        IN_PROGRESS = "in_progress", _("In progress")
        COMPLETED = "completed", _("Completed")

    resize_fields = {"image": (1200, 675)}

    title_en = models.CharField(_("Title (English)"), max_length=160)
    title_fa = models.CharField(_("Title (Persian)"), max_length=160)
    slug = models.SlugField(_("Slug"), max_length=180, unique=True, blank=True)
    status = models.CharField(
        _("Status"), max_length=20, choices=Status.choices, default=Status.COMPLETED
    )
    summary_en = models.CharField(_("Summary (English)"), max_length=300, blank=True)
    summary_fa = models.CharField(_("Summary (Persian)"), max_length=300, blank=True)
    description_en = models.TextField(_("Description (English)"), blank=True)
    description_fa = models.TextField(_("Description (Persian)"), blank=True)
    tech_stack = models.CharField(
        _("Tech stack"),
        max_length=300,
        blank=True,
        help_text=_("Comma-separated tags, for example: Django, Python, RAG"),
    )
    image = models.ImageField(
        _("Image"),
        upload_to="projects/",
        blank=True,
        help_text=_(
            "Any image is center-cropped and converted automatically to a 1200 × 675 px "
            "(16:9) JPEG. Best: a landscape screenshot at 1600 × 900 px or larger."
        ),
    )
    repo_url = models.URLField(_("Repository URL"), blank=True)
    live_url = models.URLField(_("Live URL"), blank=True)
    featured = models.BooleanField(_("Featured"), default=False)
    start_date = models.DateField(_("Start date"), blank=True, null=True)
    end_date = models.DateField(_("End date"), blank=True, null=True)
    order = models.PositiveIntegerField(_("Order"), default=0)

    class Meta:
        ordering = ["order", "-start_date", "id"]
        verbose_name = _("Project")
        verbose_name_plural = _("Projects")

    def __str__(self) -> str:
        return self.title_en

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title_en) or f"project-{self.pk or ''}"
            base = base.strip("-") or "project"
            slug = base
            counter = 2
            while Project.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def tech_tags(self) -> list[str]:
        return [tag.strip() for tag in self.tech_stack.split(",") if tag.strip()]


class Education(models.Model):
    degree_en = models.CharField(_("Degree (English)"), max_length=160)
    degree_fa = models.CharField(_("Degree (Persian)"), max_length=160)
    field_en = models.CharField(_("Field (English)"), max_length=160, blank=True)
    field_fa = models.CharField(_("Field (Persian)"), max_length=160, blank=True)
    institution = models.CharField(_("Institution"), max_length=200)
    start_date = models.DateField(_("Start date"), blank=True, null=True)
    end_date = models.DateField(_("End date"), blank=True, null=True)
    description_en = models.TextField(_("Description (English)"), blank=True)
    description_fa = models.TextField(_("Description (Persian)"), blank=True)
    order = models.PositiveIntegerField(_("Order"), default=0)

    class Meta:
        ordering = ["order", "-end_date", "id"]
        verbose_name = _("Education")
        verbose_name_plural = _("Education")

    def __str__(self) -> str:
        return f"{self.degree_en} — {self.institution}"


class Certification(ImageResizeMixin, models.Model):
    resize_fields = {"image": (800, 450)}

    name = models.CharField(_("Name"), max_length=160)
    issuer = models.CharField(_("Issuer"), max_length=160)
    issue_date = models.DateField(_("Issue date"), blank=True, null=True)
    credential_id = models.CharField(_("Credential ID"), max_length=120, blank=True)
    url = models.URLField(_("Verification URL"), blank=True)
    image = models.ImageField(
        _("Image"),
        upload_to="certifications/",
        blank=True,
        help_text=_(
            "Any image is center-cropped and converted automatically to an 800 × 450 px "
            "(16:9) JPEG. Best: a horizontal scan at 1000 × 563 px or larger."
        ),
    )
    order = models.PositiveIntegerField(_("Order"), default=0)

    class Meta:
        ordering = ["order", "-issue_date", "id"]
        verbose_name = _("Certification")
        verbose_name_plural = _("Certifications")

    def __str__(self) -> str:
        return self.name


class Testimonial(ImageResizeMixin, models.Model):
    resize_fields = {"avatar": (256, 256)}

    author = models.CharField(_("Author"), max_length=120)
    role_company = models.CharField(_("Role and company"), max_length=160, blank=True)
    quote_en = models.TextField(_("Quote (English)"))
    quote_fa = models.TextField(_("Quote (Persian)"))
    date = models.DateField(_("Date"), default=timezone.localdate)
    avatar = models.ImageField(
        _("Avatar"),
        upload_to="testimonials/",
        blank=True,
        help_text=_(
            "Any image is center-cropped and converted automatically to a 256 × 256 px "
            "square JPEG. Best: a square headshot at 512 × 512 px or larger."
        ),
    )
    published = models.BooleanField(_("Published"), default=True)
    order = models.PositiveIntegerField(_("Order"), default=0)

    class Meta:
        ordering = ["order", "-date", "id"]
        verbose_name = _("Testimonial")
        verbose_name_plural = _("Testimonials")

    def __str__(self) -> str:
        return self.author


class SocialLink(models.Model):
    ICON_CHOICES = [
        ("github", _("GitHub")),
        ("linkedin", _("LinkedIn")),
        ("telegram", _("Telegram")),
        ("mail", _("Email")),
        ("globe", _("Website")),
    ]

    platform = models.CharField(_("Platform"), max_length=80)
    url = models.CharField(_("URL"), max_length=300)
    icon = models.CharField(
        _("Icon"), max_length=20, choices=ICON_CHOICES, default="globe"
    )
    order = models.PositiveIntegerField(_("Order"), default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = _("Social link")
        verbose_name_plural = _("Social links")

    def __str__(self) -> str:
        return self.platform


class Message(models.Model):
    name = models.CharField(_("Name"), max_length=120)
    email = models.EmailField(_("Email"))
    subject = models.CharField(_("Subject"), max_length=200)
    body = models.TextField(_("Message"))
    created_at = models.DateTimeField(_("Received"), auto_now_add=True)
    ip = models.GenericIPAddressField(_("IP address"), blank=True, null=True)
    is_read = models.BooleanField(_("Read"), default=False)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = _("Message")
        verbose_name_plural = _("Messages")

    def __str__(self) -> str:
        return f"{self.subject} — {self.name}"


class SiteSettings(ImageResizeMixin, SingletonModel):
    resize_fields = {"og_image": (1200, 630)}

    site_name_en = models.CharField(_("Site name (English)"), max_length=120, default="HadiJad Resume")
    site_name_fa = models.CharField(_("Site name (Persian)"), max_length=120, default="رزومه هادی")
    meta_description_en = models.CharField(
        _("Meta description (English)"), max_length=300, blank=True
    )
    meta_description_fa = models.CharField(
        _("Meta description (Persian)"), max_length=300, blank=True
    )
    og_image = models.ImageField(
        _("Social share image"),
        upload_to="site/",
        blank=True,
        help_text=_(
            "Any image is center-cropped and converted automatically to a 1200 × 630 px "
            "JPEG for social sharing. Best: a landscape image at 1200 × 630 px or larger."
        ),
    )
    footer_note_en = models.CharField(_("Footer note (English)"), max_length=300, blank=True)
    footer_note_fa = models.CharField(_("Footer note (Persian)"), max_length=300, blank=True)
    accent_color = models.CharField(
        _("Accent color"),
        max_length=7,
        default="#2563eb",
        help_text=_("Hex color, for example #2563eb"),
    )
    default_language = models.CharField(
        _("Default language"),
        max_length=6,
        choices=[("auto", _("Automatic (IP based)")), ("fa", _("Persian")), ("en", _("English"))],
        default="auto",
    )
    contact_email = models.EmailField(_("Contact email"), blank=True)

    class Meta:
        verbose_name = _("Site settings")
        verbose_name_plural = _("Site settings")

    def __str__(self) -> str:
        return "Site settings"

    @property
    def accent_contrast(self) -> str:
        """Return a readable foreground color for the configured accent."""
        value = (self.accent_color or "").strip().lstrip("#")
        if len(value) != 6:
            return "#ffffff"
        try:
            channels = [int(value[i : i + 2], 16) / 255 for i in (0, 2, 4)]
        except ValueError:
            return "#ffffff"

        def linear(channel: float) -> float:
            return channel / 12.92 if channel <= 0.03928 else ((channel + 0.055) / 1.055) ** 2.4

        luminance = sum(weight * linear(c) for weight, c in zip((0.2126, 0.7152, 0.0722), channels))
        return "#0b1120" if luminance > 0.42 else "#ffffff"
