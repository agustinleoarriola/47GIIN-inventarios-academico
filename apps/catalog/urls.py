from django.urls import path

from . import replenishment, supplier_views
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
    path("organizaciones/<int:organization_id>/reposicion/", replenishment.replenishment_list, name="replenishment_list"),
    path("organizaciones/<int:organization_id>/reposicion/<int:pk>/", replenishment.replenishment_detail, name="replenishment_detail"),
    path("organizaciones/<int:organization_id>/presentaciones/<int:pk>/proveedor/", replenishment.assign_supplier, name="assign_supplier"),
    path("organizaciones/<int:organization_id>/proveedores/", supplier_views.supplier_list, name="supplier_list"),
    path("organizaciones/<int:organization_id>/proveedores/alta/", supplier_views.supplier_form, name="supplier_create"),
    path("organizaciones/<int:organization_id>/proveedores/<int:pk>/", supplier_views.supplier_detail, name="supplier_detail"),
    path("organizaciones/<int:organization_id>/proveedores/<int:pk>/editar/", supplier_views.supplier_form, name="supplier_update"),
    path("organizaciones/<int:organization_id>/proveedores/<int:pk>/desactivar/", supplier_views.supplier_deactivate, name="supplier_deactivate"),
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
