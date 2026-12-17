from django.db import migrations


SECTION_KEYS = [
    "about",
    "capabilities",
    "skills",
    "experience",
    "projects",
    "education",
    "testimonials",
    "contact",
]


def seed_page_sections(apps, schema_editor):
    PageSection = apps.get_model("resume", "PageSection")
    Profile = apps.get_model("resume", "Profile")
    profile = Profile.objects.filter(pk=1).first()
    visibility = {
        "skills": getattr(profile, "show_skills", True) if profile else True,
        "experience": getattr(profile, "show_experience", True) if profile else True,
        "projects": getattr(profile, "show_projects", True) if profile else True,
        "testimonials": getattr(profile, "show_testimonials", True) if profile else True,
    }
    for key in SECTION_KEYS:
        PageSection.objects.get_or_create(
            key=key,
            defaults={"is_visible": visibility.get(key, True)},
        )


def unseed_page_sections(apps, schema_editor):
    # Keep rows on reverse migration; they belong to user-editable content.
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("resume", "0002_capabilities_and_page_sections"),
    ]

    operations = [
        migrations.RunPython(seed_page_sections, unseed_page_sections),
    ]
