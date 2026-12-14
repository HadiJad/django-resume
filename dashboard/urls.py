from django.urls import path

from dashboard import views
from dashboard.registry import SPECS

urlpatterns = [
    path("", views.overview, name="dash_home"),
    path("profile/", views.profile_edit, name="dash_profile"),
    path("settings/", views.settings_edit, name="dash_settings"),
    path("security/", views.SecurityView.as_view(), name="dash_security"),
    path("messages/<int:pk>/", views.message_detail, name="dash_message_detail"),
    path(
        "messages/<int:pk>/toggle-read/",
        views.message_toggle_read,
        name="dash_message_toggle_read",
    ),
]

for spec in SPECS:
    urlpatterns += [
        path(f"{spec.slug}/", views.model_list, {"slug": spec.slug}, name="dash_list"),
        path(f"{spec.slug}/add/", views.model_create, {"slug": spec.slug}, name="dash_add"),
        path(
            f"{spec.slug}/<int:pk>/edit/",
            views.model_edit,
            {"slug": spec.slug},
            name="dash_edit",
        ),
        path(
            f"{spec.slug}/<int:pk>/delete/",
            views.model_delete,
            {"slug": spec.slug},
            name="dash_delete",
        ),
    ]
