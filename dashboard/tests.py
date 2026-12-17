"""Dashboard tests: authentication, idle timeout, CRUD and table rendering."""

from __future__ import annotations

import tempfile
import time
from datetime import date
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from dashboard.auth import clear_failed_attempts, lock_remaining_seconds
from dashboard.registry import SPECS
from resume.models import Capability, Certification, Message, PageSection, Profile, Skill

User = get_user_model()


class DashboardTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_superuser(
            username="admin", email="admin@localhost", password="admin+123456"
        )

    def setUp(self):
        cache.clear()
        self._media_dir = tempfile.TemporaryDirectory()
        self._media_override = override_settings(MEDIA_ROOT=self._media_dir.name)
        self._media_override.enable()
        self.client.force_login(self.user)

    def tearDown(self):
        self._media_override.disable()
        self._media_dir.cleanup()
        super().tearDown()


class LoginTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            username="admin", email="admin@localhost", password="admin+123456"
        )

    def test_login_page_renders(self):
        response = self.client.get(reverse("login"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="username"')

    def test_successful_login_redirects_to_dashboard(self):
        response = self.client.post(
            reverse("login"),
            {"username": "admin", "password": "admin+123456"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/dashboard/")

    def test_protected_dashboard_requires_login(self):
        response = self.client.get(reverse("dash_home"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    @override_settings(LOGIN_RATE_LIMIT_ATTEMPTS=3, LOGIN_RATE_LIMIT_SECONDS=300)
    def test_login_is_rate_limited(self):
        for _ in range(3):
            response = self.client.post(
                reverse("login"), {"username": "admin", "password": "wrong"}
            )
            self.assertEqual(response.status_code, 200)

        self.assertGreater(lock_remaining_seconds("admin", "127.0.0.1"), 0)
        response = self.client.post(
            reverse("login") + "?lang=en", {"username": "admin", "password": "wrong"}
        )
        self.assertContains(response, "Too many failed attempts")

    @override_settings(LOGIN_RATE_LIMIT_ATTEMPTS=3, LOGIN_RATE_LIMIT_SECONDS=300)
    def test_successful_login_clears_failures(self):
        for _ in range(2):
            self.client.post(reverse("login"), {"username": "admin", "password": "wrong"})
        self.client.post(reverse("login"), {"username": "admin", "password": "admin+123456"})
        self.assertEqual(lock_remaining_seconds("admin", "127.0.0.1"), 0)
        clear_failed_attempts("admin", "127.0.0.1")

    def test_persian_digit_username_is_normalized(self):
        User.objects.create_user(username="123", password="admin+123456")
        response = self.client.post(
            reverse("login"), {"username": "۱۲۳", "password": "admin+123456"}
        )
        self.assertEqual(response.status_code, 302)


class IdleTimeoutTests(DashboardTestCase):
    @override_settings(IDLE_TIMEOUT=900)
    def test_idle_session_is_logged_out(self):
        session = self.client.session
        session["_last_activity"] = time.time() - 901
        session.save()

        response = self.client.get(reverse("dash_home"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

        follow = self.client.get(response.url, {"lang": "en"}, follow=True)
        self.assertContains(follow, "signed out")

    @override_settings(IDLE_TIMEOUT=900)
    def test_active_session_is_refreshed(self):
        session = self.client.session
        session["_last_activity"] = time.time()
        session.save()
        response = self.client.get(reverse("dash_home"))
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(self.client.session["_last_activity"], session["_last_activity"])

    def test_idle_timeout_is_exposed_to_the_client(self):
        response = self.client.get(reverse("dash_home"))
        self.assertContains(response, 'data-idle-timeout="900"')


class DashboardPageTests(DashboardTestCase):
    def setUp(self):
        super().setUp()
        call_command("seed_resume", stdout=StringIO())

    def test_overview_and_singletons(self):
        for url in [
            reverse("dash_home"),
            reverse("dash_profile"),
            reverse("dash_settings"),
            reverse("dash_security"),
        ]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_every_table_page_renders(self):
        for spec in SPECS:
            with self.subTest(slug=spec.slug):
                response = self.client.get(reverse("dash_list", kwargs={"slug": spec.slug}))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "data-table")

    def test_every_create_page_renders(self):
        for spec in SPECS:
            if not spec.can_create:
                continue
            with self.subTest(slug=spec.slug):
                response = self.client.get(reverse("dash_add", kwargs={"slug": spec.slug}))
                self.assertEqual(response.status_code, 200)

    def test_edit_page_renders_for_seeded_record(self):
        skill = Skill.objects.first()
        response = self.client.get(
            reverse("dash_edit", kwargs={"slug": "skills", "pk": skill.pk})
        )
        self.assertEqual(response.status_code, 200)

    def test_read_only_page_sections_have_no_create_or_delete_actions(self):
        response = self.client.get(reverse("dash_list", kwargs={"slug": "page-sections"}))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, reverse("dash_add", kwargs={"slug": "page-sections"}))
        self.assertNotContains(response, "/delete/")
        response = self.client.get(reverse("dash_add", kwargs={"slug": "page-sections"}))
        self.assertEqual(response.status_code, 404)

    def test_overview_shows_content_hints(self):
        Profile.objects.filter(pk=1).update(email="", full_name="Hadi")
        response = self.client.get(reverse("dash_home"), {"lang": "en"})
        self.assertContains(response, "EDIT: add the full display name")
        self.assertContains(response, "EDIT: add the email address")

    def test_language_switch_translates_dashboard(self):
        cache.clear()
        response = self.client.get(reverse("dash_home"), {"lang": "en"})
        self.assertContains(response, "Overview")
        self.assertContains(response, 'dir="ltr"')
        response = self.client.get(reverse("dash_home"), {"lang": "fa"})
        self.assertContains(response, 'dir="rtl"')

    def test_dashboard_numbers_are_localized_in_persian(self):
        response = self.client.get(reverse("dash_security"), {"lang": "fa"})
        self.assertContains(response, "پس از ۹۰۰ ثانیه بی‌فعالیتی")
        self.assertContains(response, "۵ تلاش ناموفق")
        self.assertNotContains(response, "900 ثانیه")

    def test_sign_out_icon_is_present(self):
        response = self.client.get(reverse("dash_home"))
        self.assertContains(response, reverse("logout"))
        self.assertContains(response, "i-logout")

    def test_sign_out_ends_the_session(self):
        response = self.client.post(reverse("logout"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)
        protected = self.client.get(reverse("dash_home"))
        self.assertEqual(protected.status_code, 302)

    def test_clock_bar_and_picker_modes_are_present(self):
        profile = self.client.get(reverse("dash_profile"))
        self.assertContains(profile, "data-clock-date")
        self.assertContains(profile, "data-clock-time")
        self.assertContains(profile, 'data-picker="time"')
        self.assertContains(profile, 'data-picker="datetime"')
        experience = self.client.get(reverse("dash_add", kwargs={"slug": "experience"}))
        self.assertContains(experience, 'data-picker="date"')


class CrudTests(DashboardTestCase):
    def test_create_edit_delete_skill(self):
        response = self.client.post(
            reverse("dash_add", kwargs={"slug": "skills"}),
            {
                "name_en": "Ansible",
                "name_fa": "انسیبل",
                "category": "automation",
                "level": "4",
                "order": "99",
                "note_en": "",
                "note_fa": "",
            },
        )
        self.assertEqual(response.status_code, 302)
        skill = Skill.objects.get(name_en="Ansible")

        response = self.client.post(
            reverse("dash_edit", kwargs={"slug": "skills", "pk": skill.pk}),
            {
                "name_en": "Ansible",
                "name_fa": "انسیبل",
                "category": "automation",
                "level": "5",
                "order": "99",
                "note_en": "Automation",
                "note_fa": "",
            },
        )
        self.assertEqual(response.status_code, 302)
        skill.refresh_from_db()
        self.assertEqual(skill.level, 5)

        response = self.client.post(
            reverse("dash_delete", kwargs={"slug": "skills", "pk": skill.pk})
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Skill.objects.filter(pk=skill.pk).exists())

    def test_list_contains_excel_filter_columns(self):
        Skill.objects.create(name_en="Django", name_fa="جنگو", category="backend")
        response = self.client.get(reverse("dash_list", kwargs={"slug": "skills"}))
        self.assertContains(response, "data-table")
        self.assertContains(response, "table-config")
        self.assertContains(response, '"filterable": true')


class InboxTests(DashboardTestCase):
    def test_message_detail_marks_as_read(self):
        message = Message.objects.create(
            name="Employer",
            email="boss@example.com",
            subject="Offer",
            body="Let us talk about the role.",
        )
        response = self.client.get(
            reverse("dash_message_detail", kwargs={"pk": message.pk})
        )
        self.assertEqual(response.status_code, 200)
        message.refresh_from_db()
        self.assertTrue(message.is_read)


class PhotoUploadTests(DashboardTestCase):
    def _image(self):
        try:
            from PIL import Image
            from io import BytesIO

            buffer = BytesIO()
            Image.new("RGB", (1200, 800), (30, 90, 200)).save(buffer, format="JPEG")
            return SimpleUploadedFile("photo.jpg", buffer.getvalue(), content_type="image/jpeg")
        except ImportError:  # pragma: no cover
            self.skipTest("Pillow unavailable")

    def test_uploaded_photo_is_resized_and_public(self):
        profile = Profile.objects.create(
            full_name="Hadi Jad",
            job_title_en="IT specialist",
            job_title_fa="متخصص IT",
            summary_en="Summary",
            summary_fa="خلاصه",
        )
        response = self.client.post(
            reverse("dash_profile"),
            {
                "full_name": profile.full_name,
                "job_title_en": profile.job_title_en,
                "job_title_fa": profile.job_title_fa,
                "summary_en": profile.summary_en,
                "summary_fa": profile.summary_fa,
                "it_years": 8,
                "insurance_years": 12,
                "photo": self._image(),
            },
        )
        self.assertEqual(response.status_code, 302)
        profile.refresh_from_db()
        self.assertTrue(profile.photo)
        from PIL import Image as PILImage

        with PILImage.open(profile.photo.path) as image:
            self.assertEqual(image.size, (512, 512))
            self.assertEqual(image.format, "JPEG")

        public = self.client.get(reverse("home"), {"lang": "en"})
        self.assertContains(public, profile.photo.url)
        with override_settings(DEBUG=False):
            media = self.client.get(profile.photo.url)
            self.assertEqual(media.status_code, 200)
            self.assertEqual(media["Content-Type"], "image/jpeg")
            self.assertTrue(b"".join(media.streaming_content))


class ContentManagementTests(DashboardTestCase):
    def setUp(self):
        super().setUp()
        call_command("seed_resume", stdout=StringIO())

    def _image(self):
        from io import BytesIO

        from PIL import Image

        buffer = BytesIO()
        Image.new("RGB", (1000, 700), (30, 90, 200)).save(buffer, format="JPEG")
        return SimpleUploadedFile("capability.jpg", buffer.getvalue(), content_type="image/jpeg")

    def test_capability_crud_with_image_and_public_render(self):
        response = self.client.post(
            reverse("dash_add", kwargs={"slug": "capabilities"}),
            {
                "title_en": "Cloud Migration",
                "title_fa": "مهاجرت ابری",
                "description_en": "Move services to the cloud safely.",
                "description_fa": "انتقال امن سرویس‌ها به ابر.",
                "icon": "globe",
                "is_active": "on",
                "order": "5",
                "image": self._image(),
            },
        )
        self.assertEqual(response.status_code, 302)
        capability = Capability.objects.get(title_en="Cloud Migration")
        self.assertTrue(capability.image)
        from PIL import Image as PILImage

        with PILImage.open(capability.image.path) as image:
            self.assertEqual(image.size, (800, 450))
            self.assertEqual(image.format, "JPEG")
        public = self.client.get(reverse("home"), {"lang": "en"})
        self.assertContains(public, "Cloud Migration")
        self.assertContains(public, "Move services to the cloud safely.")
        self.assertContains(public, capability.image.url)

        response = self.client.post(
            reverse("dash_edit", kwargs={"slug": "capabilities", "pk": capability.pk}),
            {
                "title_en": "Cloud Migration Updated",
                "title_fa": "مهاجرت ابری",
                "description_en": "Updated description.",
                "description_fa": "توضیح به‌روز.",
                "icon": "globe",
                "order": "5",
                # is_active omitted -> unchecked / hidden
            },
        )
        self.assertEqual(response.status_code, 302)
        capability.refresh_from_db()
        self.assertFalse(capability.is_active)
        public = self.client.get(reverse("home"), {"lang": "en"})
        self.assertNotContains(public, "Cloud Migration Updated")

        response = self.client.post(
            reverse("dash_delete", kwargs={"slug": "capabilities", "pk": capability.pk})
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Capability.objects.filter(pk=capability.pk).exists())

    def test_page_section_heading_and_visibility_are_editable(self):
        section = PageSection.objects.get(key="skills")
        response = self.client.post(
            reverse("dash_edit", kwargs={"slug": "page-sections", "pk": section.pk}),
            {
                "key": "skills",
                "is_visible": "on",
                "kicker_en": "Custom Kicker",
                "kicker_fa": "برچسب دلخواه",
                "title_en": "Custom Skills Heading",
                "title_fa": "عنوان مهارت‌ها",
                "subtitle_en": "Custom subtitle text.",
                "subtitle_fa": "زیرعنوان دلخواه",
            },
        )
        self.assertEqual(response.status_code, 302)
        section.refresh_from_db()
        self.assertTrue(section.is_visible)
        public = self.client.get(reverse("home"), {"lang": "en"})
        self.assertContains(public, "Custom Skills Heading")
        self.assertContains(public, "Custom subtitle text.")

        response = self.client.post(
            reverse("dash_edit", kwargs={"slug": "page-sections", "pk": section.pk}),
            {
                "key": "skills",
                "kicker_en": "Custom Kicker",
                "kicker_fa": "برچسب دلخواه",
                "title_en": "Custom Skills Heading",
                "title_fa": "عنوان مهارت‌ها",
                "subtitle_en": "Custom subtitle text.",
                "subtitle_fa": "زیرعنوان دلخواه",
            },
        )
        self.assertEqual(response.status_code, 302)
        section.refresh_from_db()
        self.assertFalse(section.is_visible)
        public = self.client.get(reverse("home"), {"lang": "en"})
        self.assertNotContains(public, 'id="skills"')
        self.assertNotContains(public, "Custom Skills Heading")

    def test_certification_image_is_rendered_publicly(self):
        certification = Certification.objects.create(
            name="MTCNA",
            issuer="MikroTik",
            image=self._image(),
            order=1,
        )
        public = self.client.get(reverse("home"), {"lang": "en"})
        self.assertContains(public, certification.image.url)
