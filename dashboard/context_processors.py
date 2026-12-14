"""Dashboard-only template context (unread badge and completeness)."""

from __future__ import annotations

from resume.models import Message, Profile


def dashboard_context(request):
    if not request.user.is_authenticated:
        return {}
    try:
        profile = Profile.load()
        return {
            "unread_count": Message.objects.filter(is_read=False).count(),
            "completeness": profile.completeness(),
        }
    except Exception:
        return {"unread_count": 0, "completeness": None}
