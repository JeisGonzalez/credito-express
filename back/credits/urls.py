from django.urls import path
from . import views


urlpatterns = [
    path("health/", views.health, name="health"),
    path("clients/", views.clients, name="clients"),
    path("requests/", views.requests_view, name="requests"),
    path("credit/process", views.process_credit, name="process_credit"),
]
