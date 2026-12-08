"""URLs for registration, login, logout and (in demo mode only) demo login."""

from django.conf import settings
from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("register/", views.register, name="register"),
    path("login/", views.FGLoginView.as_view(), name="login"),
    path("logout/", views.FGLogoutView.as_view(), name="logout"),
]

# The one-click demo login exists only in demo mode; with DEMO_MODE off the URL is not routed at all.
if settings.DEMO_MODE:
    urlpatterns.append(path("demo/<str:role>/", views.demo_login, name="demo_login"))
