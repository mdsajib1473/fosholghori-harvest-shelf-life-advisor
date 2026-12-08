"""Root URL configuration for FosholGhori."""

from django.contrib import admin
from django.urls import include, path

from apps.common import views as common_views

urlpatterns = [
    path("", common_views.home, name="home"),
    path("lang/", common_views.set_language, name="set_language"),
    path("healthz/", common_views.healthz, name="healthz"),
    path("styleguide/", common_views.styleguide, name="styleguide"),
    path("", include("apps.lots.urls")),
    path("", include("apps.market.urls")),
    path("accounts/", include("apps.accounts.urls")),
    path("admin/", admin.site.urls),
]
