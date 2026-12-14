"""Idempotent seed command with the owner's real content.

Fields the owner still has to fill are stored as ``EDIT: …`` hints where the
column allows free text. Other missing facts stay empty and are surfaced in
the dashboard Overview as content needing attention.
"""

from django.core.management.base import BaseCommand
from django.db import transaction

from resume.models import (
    Achievement,
    Education,
    Experience,
    Profile,
    Project,
    SiteSettings,
    Skill,
    SocialLink,
)


PROFILE_SUMMARY_EN = (
    "IT professional with 8 years of hands-on experience across Windows Server "
    "administration, Ubuntu Server, MikroTik networking, and Django web development. "
    "Currently building an in-house Django RAG (Retrieval-Augmented Generation) system "
    "that answers questions directly from company files and documentation. I take "
    "servers from bare metal to a fully deployed, running website — zero to production."
)

PROFILE_SUMMARY_FA = (
    "متخصص IT با بیش از ۸ سال تجربه عملی در مدیریت ویندوز سرور، اوبونتو سرور، شبکه و "
    "کانفیگ میکروتیک، و توسعه وب با جنگو. در حال حاضر مشغول پیاده‌سازی سامانه Django RAG "
    "شرکت هستم که فایل‌ها و مستندات سازمانی را پردازش می‌کند و بر اساس آن‌ها به سؤالات "
    "پاسخ می‌دهد. راه‌اندازی صفر تا صد سرور تا استقرار و اجرای کامل وب‌سایت روی آن را "
    "به‌صورت کامل انجام می‌دهم."
)

SKILLS = [
    ("Windows Server 2016 / 2019 / 2022 / 2025", "ویندوز سرور", "infrastructure", 5, 10),
    ("Ubuntu Server (Linux administration)", "اوبونتو سرور", "infrastructure", 4, 20),
    ("Windows Client XP / 7 / 8 / 10 / 11", "ویندوز کلاینت", "infrastructure", 5, 30),
    ("Zero-to-production server provisioning", "راه‌اندازی صفر تا صد سرور", "infrastructure", 5, 40),
    ("Django & Python web development", "توسعه وب با جنگو و پایتون", "backend", 4, 50),
    ("BAT automation scripting (Windows batch)", "اسکریپت‌نویسی اتوماسیون bat", "automation", 5, 60),
    ("MikroTik RouterOS configuration", "کانفیگ میکروتیک", "networking", 3, 70),
    ("Django RAG / document AI", "هوش مصنوعی اسناد با RAG", "ai", 3, 80),
]

PROJECTS = [
    {
        "title_en": "Django RAG — Company Document Q&A",
        "title_fa": "Django RAG — پرسش و پاسخ از اسناد شرکت",
        "status": "in_progress",
        "featured": True,
        "description_en": (
            "Retrieval-Augmented Generation system built with Django: ingests company "
            "files and documentation and answers staff questions from them."
        ),
        "description_fa": (
            "سامانه RAG ساخته‌شده با جنگو: فایل‌ها و مستندات شرکت را پردازش می‌کند و "
            "بر اساس آن‌ها به سؤالات کارکنان پاسخ می‌دهد."
        ),
        "tech_stack": "Django, Python, RAG, Vector Search, LLM",
        "order": 10,
    },
    {
        "title_en": "Corporate website on Django",
        "title_fa": "وب‌سایت شرکتی با جنگو",
        "status": "completed",
        "featured": False,
        "summary_en": "EDIT: short description of the Django website(s) built.",
        "summary_fa": "EDIT: توضیح کوتاه وب‌سایت(های) جنگو ساخته‌شده.",
        "order": 20,
    },
    {
        "title_en": "Windows automation toolkit (.bat)",
        "title_fa": "جعبه‌ابزار اتوماسیون ویندوز (.bat)",
        "status": "completed",
        "featured": False,
        "summary_en": "EDIT: what it automated and how much time it saved.",
        "summary_fa": "EDIT: چه کاری را خودکار کرد و چه مقدار زمان صرفه‌جویی شد.",
        "order": 30,
    },
]


class Command(BaseCommand):
    help = "Seed the database with the owner's real resume content (idempotent)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--force",
            action="store_true",
            help="Re-apply seed defaults even when content already exists.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        force = options["force"]
        if Profile.objects.exists() and not force:
            self.stdout.write("Seed data already present; nothing to do.")
            return

        self._seed_profile(force)
        self._seed_skills()
        self._seed_experience()
        self._seed_projects()
        self._seed_education()
        self._seed_social_links()
        self._seed_site_settings(force)
        self.stdout.write("Seed data is ready.")

    def _seed_profile(self, force: bool):
        defaults = {
            "full_name": "Hadi",
            "job_title_en": "IT Infrastructure Specialist & Django Developer",
            "job_title_fa": "متخصص زیرساخت IT و توسعه‌دهنده Django",
            "summary_en": PROFILE_SUMMARY_EN,
            "summary_fa": PROFILE_SUMMARY_FA,
            "github_url": "https://github.com/HadiJad",
            "insurance_years": 12,
            "show_insurance_years": False,
            "willing_remote": True,
            "availability_open": True,
            "it_years": 8,
        }
        profile, created = Profile.objects.get_or_create(pk=1, defaults=defaults)
        if not created and force:
            for key, value in defaults.items():
                setattr(profile, key, value)
            profile.save()
        self.stdout.write(f"Profile: {'created' if created else 'kept'}.")

    def _seed_skills(self):
        created = 0
        for name_en, name_fa, category, level, order in SKILLS:
            _obj, was_created = Skill.objects.get_or_create(
                name_en=name_en,
                defaults={
                    "name_fa": name_fa,
                    "category": category,
                    "level": level,
                    "order": order,
                },
            )
            created += int(was_created)
        self.stdout.write(f"Skills: {created} created.")

    def _seed_experience(self):
        experience, created = Experience.objects.get_or_create(
            company="EDIT: employer name(s)",
            role_en="IT Administrator & Infrastructure Engineer",
            defaults={
                "role_fa": "کارشناس IT و زیرساخت",
                "is_current": True,
                "order": 10,
                "description_en": (
                    "8 years of IT operations across Windows/Linux servers, "
                    "networking and internal tooling."
                ),
                "description_fa": (
                    "۸ سال عملیات IT در سرورهای ویندوز و لینوکس، شبکه و ابزارهای داخلی."
                ),
            },
        )
        Achievement.objects.get_or_create(
            experience=experience,
            text_en="EDIT: quantified achievements (e.g., uptime %, number of servers managed, number of supported users, time saved by automation)",
            defaults={
                "text_fa": "EDIT: دستاوردهای کمّی (مثلاً درصد آپ‌تایم، تعداد سرورهای مدیریت‌شده، تعداد کاربران پشتیبانی‌شده، زمان صرفه‌جویی‌شده با اتوماسیون)",
                "order": 10,
            },
        )
        self.stdout.write(f"Experience: {'created' if created else 'kept'}.")

    def _seed_projects(self):
        created = 0
        for item in PROJECTS:
            _obj, was_created = Project.objects.get_or_create(
                title_en=item["title_en"],
                defaults=item,
            )
            created += int(was_created)
        self.stdout.write(f"Projects: {created} created.")

    def _seed_education(self):
        _obj, created = Education.objects.get_or_create(
            degree_en="B.Sc. in Technology — Software Engineering",
            defaults={
                "degree_fa": "مهندسی تکنولوژی نرم‌افزار",
                "institution": "Islamic Azad University",
                "order": 10,
            },
        )
        self.stdout.write(f"Education: {'created' if created else 'kept'}.")

    def _seed_social_links(self):
        _obj, created = SocialLink.objects.get_or_create(
            platform="GitHub",
            defaults={"url": "https://github.com/HadiJad", "icon": "github", "order": 10},
        )
        self.stdout.write(f"Social links: {int(created)} created.")

    def _seed_site_settings(self, force: bool):
        defaults = {
            "site_name_en": "HadiJad Resume",
            "site_name_fa": "رزومه هادی",
            "default_language": "auto",
        }
        settings_obj, created = SiteSettings.objects.get_or_create(pk=1, defaults=defaults)
        if not created and force:
            for key, value in defaults.items():
                setattr(settings_obj, key, value)
            settings_obj.save()
        self.stdout.write(f"Site settings: {'created' if created else 'kept'}.")
