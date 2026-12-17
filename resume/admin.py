"""Django admin registrations (secondary management interface)."""

from django.contrib import admin

from resume import models


@admin.register(models.Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("full_name", "job_title_en", "updated_at")


@admin.register(models.Capability)
class CapabilityAdmin(admin.ModelAdmin):
    list_display = ("title_en", "icon", "is_active", "order")
    list_filter = ("is_active", "icon")


@admin.register(models.PageSection)
class PageSectionAdmin(admin.ModelAdmin):
    list_display = ("key", "title_en", "title_fa", "is_visible")
    list_filter = ("is_visible",)


@admin.register(models.Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("name_en", "category", "level", "order")
    list_filter = ("category",)
    ordering = ("order",)


class AchievementInline(admin.TabularInline):
    model = models.Achievement
    extra = 1


@admin.register(models.Experience)
class ExperienceAdmin(admin.ModelAdmin):
    list_display = ("company", "role_en", "start_date", "end_date", "is_current")
    inlines = [AchievementInline]


@admin.register(models.Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("title_en", "status", "featured", "order")
    list_filter = ("status", "featured")
    prepopulated_fields = {"slug": ("title_en",)}


@admin.register(models.Education)
class EducationAdmin(admin.ModelAdmin):
    list_display = ("degree_en", "institution", "end_date")


@admin.register(models.Certification)
class CertificationAdmin(admin.ModelAdmin):
    list_display = ("name", "issuer", "issue_date")


@admin.register(models.Testimonial)
class TestimonialAdmin(admin.ModelAdmin):
    list_display = ("author", "role_company", "published", "date")


@admin.register(models.SocialLink)
class SocialLinkAdmin(admin.ModelAdmin):
    list_display = ("platform", "icon", "order")


@admin.register(models.Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("subject", "name", "email", "created_at", "is_read")
    list_filter = ("is_read",)
    search_fields = ("name", "email", "subject", "body")


@admin.register(models.SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    list_display = ("site_name_en", "default_language")
