"""Rutas raíz de autenticación y módulos."""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path
from apps.access.views import ProjectLoginView
urlpatterns = [
    path("admin/", admin.site.urls), path("accounts/login/", ProjectLoginView.as_view(template_name="access/login.html"), name="login"), path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("acceso/", include("apps.access.urls")), path("reposicion/", include("apps.replenishment.urls")), path("catalogo/", include("apps.catalog.urls")), path("recetas/", include("apps.recipes.urls")), path("preparaciones/", include("apps.preparations.urls")), path("inventario/", include("apps.inventory.urls")),
]
