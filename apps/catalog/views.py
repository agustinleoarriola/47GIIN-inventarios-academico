"""Consulta de solo lectura limitada a la organización de la membresía."""
from django.shortcuts import render

from apps.access.authorization import require_organization_profiles
from apps.access.models import OrganizationMembership
from apps.units.services import convert_quantity

from .models import RawMaterial


@require_organization_profiles(
    OrganizationMembership.Profile.RESPONSABLE,
    OrganizationMembership.Profile.ADMINISTRACION,
)
def material_list(request):
    materials = (
        RawMaterial.objects.filter(
            organization=request.organization_membership.organization,
            is_active=True,
        )
        .select_related("base_unit")
        .prefetch_related("presentations__package_unit")
    )
    rows = []
    for material in materials:
        presentations = []
        for presentation in material.presentations.filter(is_active=True):
            base_quantity = convert_quantity(
                presentation.package_quantity,
                presentation.package_unit,
                material.base_unit,
            )
            presentations.append({
                "presentation": presentation,
                "base_quantity": base_quantity,
            })
        rows.append({"material": material, "presentations": presentations})
    return render(request, "catalog/material_list.html", {"rows": rows})
