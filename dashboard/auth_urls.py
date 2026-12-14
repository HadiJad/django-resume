from django.conf import settings
from django.contrib.auth.views import LogoutView
from django.urls import path

from dashboard.auth import RateLimitedLoginView

urlpatterns = [
    path("login/", RateLimitedLoginView.as_view(), name="login"),
    path(
        "logout/",
        LogoutView.as_view(next_page=settings.LOGIN_URL),
        name="logout",
    ),
]
