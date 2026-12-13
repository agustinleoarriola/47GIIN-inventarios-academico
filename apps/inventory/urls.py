from django.urls import path
from . import views

app_name = "inventory"
urlpatterns = [
    path("organizaciones/<int:organization_id>/movimientos/", views.movement_report, name="movement_report"),
]
