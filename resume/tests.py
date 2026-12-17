"""Tests for models, utilities, localization, seeding and the public site."""

from __future__ import annotations

import re
import tempfile
from datetime import date, datetime, time
from io import BytesIO, StringIO
from pathlib import Path

from django.conf import settings
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone, translation

from resume import utils
from resume.models import (
    Achievement,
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

BASE_DIR = Path(settings.BASE_DIR)


class DigitUtilityTests(TestCase):
    def test_to_fa_digits(self):
        self.assertEqual(utils.to_fa_digits("2026-12-14"), "۲۰۲۶-۱۲-۱۴")
        self.assertEqual(utils.to_fa_digits(None), "")
        self.assertEqual(utils.to_fa_digits(42), "۴۲")

    def test_normalize_digits(self):
        self.assertEqual(utils.normalize_digits("۰۱۲۳۴۵۶۷۸۹"), "0123456789")
        self.assertEqual(utils.normalize_digits("٠١٢٣٤٥٦٧٨٩"), "0123456789")
        self.assertEqual(utils.normalize_digits(42), 42)
        self.assertEqual(utils.normalize_digits("Django 5.2"), "Django 5.2")

    def test_localize_number(self):
        self.assertEqual(utils.localize_number(1405, "fa"), "۱۴۰۵")
        self.assertEqual(utils.localize_number(1405, "en"), "1405")
        self.assertEqual(utils.localize_number(None, "fa"), "")

    def test_format_date(self):
        value = date(2026, 3, 21)
        self.assertEqual(utils.format_date(value, "en"), "2026-03-21")
        self.assertEqual(utils.format_date(value, "fa"), "۱۴۰۵/۰۱/۰۱")
        self.assertEqual(utils.format_date(None, "fa"), "")

    def test_format_time(self):
        value = time(9, 5, 7)
        self.assertEqual(utils.format_time(value, "en"), "09:05:07")
        self.assertEqual(utils.format_time(value, "fa"), "۰۹:۰۵:۰۷")

    def test_format_datetime(self):
        value = timezone.make_aware(datetime(2026, 3, 21, 9, 5, 7))
        self.assertEqual(utils.format_datetime(value, "en"), "2026-03-21 09:05")
        self.assertEqual(utils.format_datetime(value, "en", seconds=True), "2026-03-21 09:05:07")
        self.assertIn("۱۴۰۵/۰۱/۰۱", utils.format_datetime(value, "fa"))

    def test_format_month(self):
        value = date(2026, 3, 21)
        self.assertEqual(utils.format_month(value, "en"), "2026-03")
        self.assertEqual(utils.format_month(value, "fa"), "۱۴۰۵/۰۱")

    def test_iso_helpers(self):
        self.assertEqual(utils.iso_date(date(2026, 3, 21)), "2026-03-21")
        self.assertEqual(utils.iso_date(time(9, 5)), "09:05:00")
        self.assertEqual(
            utils.iso_datetime(datetime(2026, 3, 21, 9, 5, 7)),
            "2026-03-21T09:05:07",
        )


class JalaliConversionTests(TestCase):
    def test_known_round_trip(self):
        import jdatetime

        gregorian = date(2026, 3, 21)
        jalali = jdatetime.date.fromgregorian(date=gregorian)
        self.assertEqual((jalali.year, jalali.month, jalali.day), (1405, 1, 1))
        self.assertEqual(jalali.togregorian(), gregorian)

    def test_multiple_dates_round_trip(self):
        import jdatetime

        for value in [date(1990, 1, 1), date(2000, 2, 29), date(2024, 12, 31), date(2026, 12, 14)]:
            self.assertEqual(jdatetime.date.fromgregorian(date=value).togregorian(), value)

    def test_leap_year_round_trip(self):
        import jdatetime

        for value in [date(2024, 2, 29), date(2028, 2, 29)]:
            self.assertEqual(jdatetime.date.fromgregorian(date=value).togregorian(), value)


class LanguageResolutionTests(TestCase):
    def setUp(self):
        cache.clear()

    def _request(self, *, query="", cookie="", remote="127.0.0.1"):
        from django.test import RequestFactory

        request = RequestFactory().get("/", {"lang": query.split("=", 1)[1]} if query else None)
        request.META["REMOTE_ADDR"] = remote
        if cookie:
            request.COOKIES[settings.LANGUAGE_COOKIE_NAME] = cookie
        return request

    def test_private_ip_defaults_to_fa(self):
        from resume.i18n import resolve_language

        self.assertEqual(resolve_language(self._request(remote="192.168.1.10")), "fa")
        self.assertEqual(resolve_language(self._request(remote="10.0.0.1")), "fa")

    def test_query_overrides_everything(self):
        from resume.i18n import resolve_language

        self.assertEqual(resolve_language(self._request(query="lang=en", cookie="fa")), "en")

    def test_cookie_is_used_without_query(self):
        from resume.i18n import resolve_language

        self.assertEqual(resolve_language(self._request(cookie="en")), "en")

    @override_settings(DEFAULT_LANGUAGE="en", GEOIP_DB="")
    def test_public_ip_without_database_uses_default(self):
        from resume.i18n import resolve_language

        self.assertEqual(resolve_language(self._request(remote="8.8.8.8")), "en")

    def test_country_mapping(self):
        from resume.i18n import language_for_country

        self.assertEqual(language_for_country("IR"), "fa")
        self.assertEqual(language_for_country("DE"), "en")
        self.assertIsNone(language_for_country(None))

    def test_private_ip_detection(self):
        from resume.i18n import is_private_ip

        self.assertTrue(is_private_ip("127.0.0.1"))
        self.assertTrue(is_private_ip("::1"))
        self.assertTrue(is_private_ip("172.16.0.1"))
        self.assertFalse(is_private_ip("8.8.8.8"))
        self.assertFalse(is_private_ip("not-an-ip"))

    def test_forced_site_language_wins_over_ip(self):
        from resume.i18n import resolve_language

        site = SiteSettings.load()
        site.default_language = "en"
        site.save()
        self.assertEqual(resolve_language(self._request(remote="192.168.1.10")), "en")


class ProfileModelTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_initials(self):
        self.assertEqual(Profile(full_name="Hadi Jad").initials, "HJ")
        self.assertEqual(Profile(full_name="Hadi").initials, "HA")
        self.assertEqual(Profile(full_name="").initials, "H")

    def test_completeness_progresses(self):
        profile = Profile.objects.create(
            full_name="Hadi",
            job_title_en="IT",
            job_title_fa="IT",
            summary_en="Summary",
            summary_fa="خلاصه",
            github_url="https://github.com/example",
            email="hadi@example.com",
        )
        initial = profile.completeness()
        self.assertEqual(initial["total"], 7)
        self.assertEqual(initial["done"], 3)  # summary + GitHub + contact
        self.assertEqual(initial["percent"], 43)

        for index in range(3):
            Skill.objects.create(name_en=f"Skill {index}", name_fa=f"مهارت {index}")
        experience = Experience.objects.create(
            company="Example",
            role_en="Admin",
            role_fa="مدیر",
            start_date=date(2018, 1, 1),
        )
        Achievement.objects.create(
            experience=experience, text_en="Kept uptime at 99.9%", text_fa="آپ‌تایم ۹۹.۹٪"
        )
        Project.objects.create(title_en="Project", title_fa="پروژه")
        profile.github_url = "https://github.com/HadiJad"
        profile.save()

        final = profile.completeness()
        self.assertEqual(final["done"], 6)  # photo is still missing
        self.assertEqual(final["percent"], 86)

    def test_years_in_it_uses_earliest_experience(self):
        profile = Profile.objects.create(
            full_name="Hadi",
            job_title_en="IT",
            job_title_fa="IT",
            summary_en="Summary",
            summary_fa="خلاصه",
            it_years=2,
        )
        Experience.objects.create(
            company="Old",
            role_en="Admin",
            role_fa="مدیر",
            start_date=date(2010, 5, 1),
        )
        self.assertGreaterEqual(profile.years_in_it, timezone.localdate().year - 2010)

    def test_accent_contrast_for_site_settings(self):
        site = SiteSettings(accent_color="#ffffff")
        self.assertEqual(site.accent_contrast, "#0b1120")
        site.accent_color = "#000000"
        self.assertEqual(site.accent_contrast, "#ffffff")
        site.accent_color = "nope"
        self.assertEqual(site.accent_contrast, "#ffffff")


class SeedCommandTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_seed_is_idempotent(self):
        out = StringIO()
        call_command("seed_resume", stdout=out)
        counts = {
            "skills": Skill.objects.count(),
            "experience": Experience.objects.count(),
            "projects": Project.objects.count(),
            "achievements": Achievement.objects.count(),
        }
        self.assertGreater(counts["skills"], 0)
        self.assertGreater(counts["projects"], 0)

        second = StringIO()
        call_command("seed_resume", stdout=second)
        self.assertEqual(Skill.objects.count(), counts["skills"])
        self.assertEqual(Experience.objects.count(), counts["experience"])
        self.assertEqual(Project.objects.count(), counts["projects"])
        self.assertEqual(Achievement.objects.count(), counts["achievements"])
        self.assertIn("already present", second.getvalue())
        self.assertGreater(Capability.objects.count(), 0)
        self.assertEqual(PageSection.objects.count(), len(PageSection.Key.values))

    def test_seed_creates_profile_and_settings(self):
        call_command("seed_resume", stdout=StringIO())
        self.assertTrue(Profile.objects.filter(pk=1).exists())
        self.assertTrue(SiteSettings.objects.filter(pk=1).exists())
        self.assertTrue(Capability.objects.exists())
        self.assertEqual(PageSection.objects.count(), len(PageSection.Key.values))


class ContactFormTests(TestCase):
    def setUp(self):
        cache.clear()
        call_command("seed_resume", stdout=StringIO())

    def test_valid_contact_is_stored_with_ip(self):
        response = self.client.post(
            reverse("contact"),
            {
                "name": "Employer",
                "email": "boss@example.com",
                "subject": "Job offer",
                "body": "We would like to discuss a role with you.",
            },
            REMOTE_ADDR="192.168.1.20",
        )
        self.assertEqual(response.status_code, 302)
        message = Message.objects.get()
        self.assertEqual(message.name, "Employer")
        self.assertEqual(message.ip, "192.168.1.20")
        self.assertFalse(message.is_read)

    def test_persian_digits_are_normalized(self):
        response = self.client.post(
            reverse("contact"),
            {
                "name": "کارفرما",
                "email": "boss@example.com",
                "subject": "تماس ۱۲۳",
                "body": "لطفاً دربارهٔ موقعیت شغلی ۱۴۰۵ صحبت کنیم.",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Message.objects.get().subject, "تماس 123")

    def test_short_body_is_rejected(self):
        response = self.client.post(
            reverse("contact"),
            {"name": "A", "email": "a@example.com", "subject": "Hi", "body": "short"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Message.objects.exists())


class PublicSiteTests(TestCase):
    def setUp(self):
        cache.clear()
        call_command("seed_resume", stdout=StringIO())

    def test_home_renders_in_both_languages(self):
        for lang in ("fa", "en"):
            response = self.client.get(reverse("home"), {"lang": lang})
            self.assertEqual(response.status_code, 200)
            content = response.content.decode()
            self.assertIn("Hadi", content)
            self.assertIn('dir="rtl"' if lang == "fa" else 'dir="ltr"', content)
            self.assertIn("Content-Language", response)

    def test_language_cookie_is_set(self):
        response = self.client.get(reverse("home"), {"lang": "en"})
        self.assertEqual(response.cookies[settings.LANGUAGE_COOKIE_NAME].value, "en")

    def test_edit_hints_are_hidden_publicly(self):
        response = self.client.get(reverse("home"), {"lang": "en"})
        self.assertNotContains(response, "EDIT:")

    def test_print_view_and_seo_endpoints(self):
        self.assertEqual(self.client.get(reverse("cv_print")).status_code, 200)
        sitemap = self.client.get(reverse("sitemap"))
        self.assertEqual(sitemap.status_code, 200)
        self.assertIn(b"<urlset", sitemap.content)
        robots = self.client.get(reverse("robots"))
        self.assertEqual(robots.status_code, 200)
        self.assertIn(b"Disallow: /dashboard/", robots.content)

    def test_security_headers(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response["X-Frame-Options"], "DENY")
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response["Referrer-Policy"], "strict-origin-when-cross-origin")

    def test_capabilities_and_page_sections_render(self):
        Capability.objects.create(
            title_en="Custom Capability",
            title_fa="توانمندی سفارشی",
            description_en="Capability description.",
            description_fa="توضیح توانمندی.",
            icon="shield",
            order=1,
        )
        section = PageSection.objects.get(key="about")
        section.kicker_en = "Custom About Kicker"
        section.title_en = "Custom About Heading"
        section.save()
        en = self.client.get(reverse("home"), {"lang": "en"})
        self.assertContains(en, "Custom Capability")
        self.assertContains(en, "Capability description.")
        self.assertContains(en, "Custom About Heading")
        fa = self.client.get(reverse("home"), {"lang": "fa"})
        self.assertContains(fa, "توانمندی سفارشی")
        self.assertContains(fa, "توضیح توانمندی.")

    def test_pwa_manifest_and_icons(self):
        for lang in ("fa", "en"):
            response = self.client.get(reverse("home"), {"lang": lang})
            self.assertContains(response, 'rel="manifest"')
            self.assertContains(response, 'name="theme-color"')
            self.assertContains(response, "js/pwa.js")
        manifest = self.client.get(reverse("webmanifest"))
        self.assertEqual(manifest.status_code, 200)
        self.assertIn("application/manifest+json", manifest["Content-Type"])
        import json

        data = json.loads(manifest.content.decode())
        self.assertEqual(data["display"], "standalone")
        self.assertEqual(data["start_url"], "/")
        sizes = {icon["sizes"] for icon in data["icons"]}
        self.assertIn("192x192", sizes)
        self.assertIn("512x512", sizes)
        for icon in data["icons"]:
            icon_path = BASE_DIR / icon["src"].lstrip("/")
            self.assertTrue(icon_path.is_file(), icon["src"])

    def test_service_worker_and_offline_page(self):
        sw = self.client.get(reverse("service_worker"))
        self.assertEqual(sw.status_code, 200)
        self.assertIn("javascript", sw["Content-Type"])
        self.assertEqual(sw["Service-Worker-Allowed"], "/")
        self.assertIn(b"addEventListener('fetch'", sw.content)
        offline = self.client.get(reverse("offline"), {"lang": "en"})
        self.assertEqual(offline.status_code, 200)
        self.assertContains(offline, "offline")


class OfflineAssetAuditTests(TestCase):
    """The offline-first guarantee is also enforced by the test suite."""

    URL_PATTERN = re.compile(r"https?://", re.IGNORECASE)

    def _scan(self, *directory_names):
        offenders = []
        for directory in directory_names:
            root = BASE_DIR / directory
            for path in root.rglob("*"):
                if not path.is_file() or path.suffix.lower() not in {
                    ".html", ".css", ".js", ".svg", ".txt", ".md"
                }:
                    continue
                text = path.read_text(encoding="utf-8", errors="ignore")
                for match in self.URL_PATTERN.finditer(text):
                    line = text.count("\n", 0, match.start()) + 1
                    offenders.append(f"{path.relative_to(BASE_DIR)}:{line}")
        self.assertEqual(offenders, [], "External asset references found")

    def test_templates_have_no_external_assets(self):
        self._scan("templates")

    def test_static_files_have_no_external_assets(self):
        self._scan("static")


class ImagePipelineTests(TestCase):
    def setUp(self):
        cache.clear()
        self._media_dir = tempfile.TemporaryDirectory()
        self._media_override = override_settings(MEDIA_ROOT=self._media_dir.name)
        self._media_override.enable()

    def tearDown(self):
        self._media_override.disable()
        self._media_dir.cleanup()
        super().tearDown()

    def _upload(self, width, height, name="image.png", mode="RGB"):
        try:
            from PIL import Image
        except ImportError:  # pragma: no cover
            self.skipTest("Pillow unavailable")
        buffer = BytesIO()
        color = (30, 90, 200, 128) if mode == "RGBA" else (30, 90, 200)
        Image.new(mode, (width, height), color).save(buffer, format="PNG")
        return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")

    def _size(self, field_file):
        from PIL import Image

        with Image.open(field_file.path) as image:
            self.assertEqual(image.format, "JPEG")
            return image.size

    def test_every_image_field_is_converted_to_standard_size(self):
        profile = Profile.objects.create(
            full_name="Hadi Test",
            job_title_en="Engineer",
            job_title_fa="مهندس",
            summary_en="Summary",
            summary_fa="خلاصه",
            photo=self._upload(1000, 600, "portrait.png", "RGBA"),
        )
        capability = Capability.objects.create(
            title_en="Capability",
            title_fa="توانمندی",
            image=self._upload(500, 800, "capability.png"),
        )
        project = Project.objects.create(
            title_en="Project",
            title_fa="پروژه",
            image=self._upload(1000, 700, "project.png"),
        )
        certification = Certification.objects.create(
            name="Cert",
            issuer="Issuer",
            image=self._upload(640, 480, "cert.png"),
        )
        testimonial = Testimonial.objects.create(
            author="Author",
            quote_en="Great work",
            quote_fa="کار عالی",
            avatar=self._upload(300, 500, "avatar.png"),
        )
        site = SiteSettings.load()
        site.og_image = self._upload(800, 800, "og.png")
        site.save()

        self.assertEqual(self._size(profile.photo), (512, 512))
        self.assertEqual(self._size(capability.image), (800, 450))
        self.assertEqual(self._size(project.image), (1200, 675))
        self.assertEqual(self._size(certification.image), (800, 450))
        self.assertEqual(self._size(testimonial.avatar), (256, 256))
        self.assertEqual(self._size(site.og_image), (1200, 630))

    def test_normalize_media_converts_legacy_files_once(self):
        profile = Profile.objects.create(
            full_name="Legacy",
            job_title_en="Role",
            job_title_fa="نقش",
            summary_en="Summary",
            summary_fa="خلاصه",
        )
        legacy_dir = Path(settings.MEDIA_ROOT) / "profile"
        legacy_dir.mkdir(parents=True, exist_ok=True)
        from PIL import Image

        legacy_path = legacy_dir / "legacy.jpg"
        Image.new("RGB", (1200, 800), (200, 40, 40)).save(legacy_path, format="JPEG")
        Profile.objects.filter(pk=profile.pk).update(photo="profile/legacy.jpg")
        cache.clear()

        out = StringIO()
        call_command("normalize_media", stdout=out)
        profile.refresh_from_db()
        self.assertNotEqual(profile.photo.name, "profile/legacy.jpg")
        self.assertEqual(self._size(profile.photo), (512, 512))
        self.assertFalse(legacy_path.exists())
        self.assertIn("Normalized 1 image(s).", out.getvalue())

        first_name = profile.photo.name
        out = StringIO()
        call_command("normalize_media", stdout=out)
        profile.refresh_from_db()
        self.assertEqual(profile.photo.name, first_name)
        self.assertIn("already match", out.getvalue())

    def test_media_is_served_when_debug_is_false(self):
        media_dir = Path(settings.MEDIA_ROOT) / "profile"
        media_dir.mkdir(parents=True, exist_ok=True)
        media_path = media_dir / "served.jpg"
        media_path.write_bytes(b"fake-jpeg-bytes")
        with override_settings(DEBUG=False):
            response = self.client.get("/media/profile/served.jpg")
            missing = self.client.get("/media/profile/missing.jpg")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/jpeg")
        self.assertEqual(b"".join(response.streaming_content), b"fake-jpeg-bytes")
        self.assertEqual(missing.status_code, 404)
