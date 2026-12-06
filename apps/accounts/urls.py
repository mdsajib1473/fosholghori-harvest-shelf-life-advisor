"""URLs for registration, login and logout."""

from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("register/", views.register, name="register"),
    path("login/", views.FGLoginView.as_view(), name="login"),
    path("logout/", views.FGLogoutView.as_view(), name="logout"),
]
