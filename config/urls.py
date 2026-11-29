"""Rutas raíz; solo incluye el panel integrado de administración."""
from django.contrib import admin
from django.urls import path

urlpatterns = [
    path("admin/", admin.site.urls),
]
