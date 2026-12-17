from django.urls import path

from resume import views

urlpatterns = [
    path("", views.home, name="home"),
    path("contact/", views.contact, name="contact"),
    path("cv/print/", views.cv_print, name="cv_print"),
    path("sitemap.xml", views.sitemap, name="sitemap"),
    path("robots.txt", views.robots, name="robots"),
    path("sw.js", views.service_worker, name="service_worker"),
    path("manifest.webmanifest", views.webmanifest, name="webmanifest"),
    path("offline/", views.offline, name="offline"),
]
