"""URLs for the buyer board and buyer requests."""

from django.urls import path

from . import views

urlpatterns = [
    path("market/", views.board, name="market_board"),
    path("market/lots/<int:pk>/request/", views.request_create, name="request_create"),
    path("market/requests/", views.my_requests, name="my_requests"),
    path("market/requests/<int:pk>/accept/", views.request_accept, name="request_accept"),
    path("market/requests/<int:pk>/decline/", views.request_decline, name="request_decline"),
]
