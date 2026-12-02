from django.urls import path

from .views import (
    material_create,
    material_deactivate,
    material_detail,
    material_list,
    material_update,
    presentation_create,
    presentation_deactivate,
    presentation_update,
)

app_name = "catalog"
urlpatterns = [
    path("", material_list, name="material_list"),
    path("alta/", material_create, name="material_create"),
    path("<int:material_id>/", material_detail, name="material_detail"),
    path("<int:material_id>/editar/", material_update, name="material_update"),
    path("<int:material_id>/baja/", material_deactivate, name="material_deactivate"),
    path(
        "<int:material_id>/presentaciones/alta/",
        presentation_create,
        name="presentation_create",
    ),
    path(
        "<int:material_id>/presentaciones/<int:presentation_id>/editar/",
        presentation_update,
        name="presentation_update",
    ),
    path(
        "<int:material_id>/presentaciones/<int:presentation_id>/baja/",
        presentation_deactivate,
        name="presentation_deactivate",
    ),
]
