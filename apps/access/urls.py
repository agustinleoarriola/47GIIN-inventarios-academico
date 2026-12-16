from django.urls import path
from . import views

app_name = "access"
urlpatterns = [
    path("prueba/", views.protected_test, name="protected_test"),
    path("organizaciones/<int:organization_id>/inicio-bartender/", views.bartender_home, name="bartender_home"),
    path("organizaciones/", views.organization_list, name="organization_list"),
    path("organizaciones/alta/", views.organization_create, name="organization_create"),
    path("organizaciones/<int:organization_id>/", views.organization_detail, name="organization_detail"),
    path("organizaciones/<int:organization_id>/editar/", views.organization_update, name="organization_update"),
    path("organizaciones/<int:organization_id>/desactivar/", views.organization_deactivate, name="organization_deactivate"),
]

