"""URLs for lots."""

from django.urls import path

from . import views

urlpatterns = [
    path("quick/", views.quick, name="quick"),
    path("lots/", views.dashboard, name="lot_dashboard"),
    path("lots/new/", views.lot_create, name="lot_create"),
    path("lots/<int:pk>/", views.lot_detail, name="lot_detail"),
    path("lots/<int:pk>/edit/", views.lot_edit, name="lot_edit"),
    path("lots/<int:pk>/publish/", views.lot_publish, name="lot_publish"),
    path("lots/<int:pk>/close/", views.lot_close, name="lot_close"),
    path("lots/<int:pk>/plan/", views.lot_plan, name="lot_plan"),
    path("lots/<int:pk>/advice/", views.lot_advice, name="lot_advice"),
]
