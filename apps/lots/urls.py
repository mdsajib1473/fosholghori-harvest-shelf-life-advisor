"""URLs for lots."""

from django.urls import path

from . import views

urlpatterns = [
    path("quick/", views.quick, name="quick"),
]
