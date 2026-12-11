"""Catálogo multiorganización: consulta I1 y mantenimiento acotado a T11."""
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.access.authorization import require_organization_profiles
from apps.access.models import OrganizationMembership
from apps.units.exceptions import UnitConversionError
from apps.units.services import convert_quantity

from .forms import CommercialPresentationForm, RawMaterialCreateForm, RawMaterialUpdateForm
from .models import CommercialPresentation, RawMaterial


def _materials_for_membership(request):
    return RawMaterial.objects.filter(
        organization=request.organization_membership.organization
    ).select_related("base_unit")


def _presentations_for_material(material):
    return CommercialPresentation.objects.filter(material=material).select_related(
        "package_unit"
    )


def _presentation_display(presentation, base_unit):
    try:
        return {
            "presentation": presentation,
            "base_quantity": convert_quantity(
                presentation.package_quantity,
                presentation.package_unit,
                base_unit,
            ),
            "conversion_error": None,
        }
    except UnitConversionError as exc:
        # A legacy row written before T11 validation must not break read-only pages.
        return {
            "presentation": presentation,
            "base_quantity": None,
            "conversion_error": (
                "Equivalencia no disponible: la cantidad no puede representarse "
                f"con la precisión admitida ({exc})."
            ),
        }


def _can_manage(request):
    return (
        request.organization_membership.profile
        == OrganizationMembership.Profile.RESPONSABLE
    )


@require_organization_profiles(
    OrganizationMembership.Profile.RESPONSABLE,
    OrganizationMembership.Profile.ADMINISTRACION,
)
def material_list(request):
    materials = (
        _materials_for_membership(request)
        .filter(is_active=True)
        .prefetch_related("presentations__package_unit")
    )
    rows = []
    for material in materials:
        presentations = []
        for presentation in material.presentations.filter(is_active=True):
            presentations.append(_presentation_display(presentation, material.base_unit))
        rows.append({"material": material, "presentations": presentations})
    return render(
        request,
        "catalog/material_list.html",
        {"rows": rows, "can_manage": _can_manage(request)},
    )


@require_organization_profiles(
    OrganizationMembership.Profile.RESPONSABLE,
    OrganizationMembership.Profile.ADMINISTRACION,
)
def material_detail(request, material_id):
    material = get_object_or_404(_materials_for_membership(request), pk=material_id)
    presentations = []
    for presentation in _presentations_for_material(material):
        presentations.append(_presentation_display(presentation, material.base_unit))
    return render(
        request,
        "catalog/material_detail.html",
        {
            "material": material,
            "presentations": presentations,
            "can_manage": _can_manage(request),
        },
    )


@require_organization_profiles(OrganizationMembership.Profile.RESPONSABLE)
def material_create(request):
    organization = request.organization_membership.organization
    form = RawMaterialCreateForm(request.POST or None, organization=organization)
    if request.method == "POST" and form.is_valid():
        material = form.save(commit=False)
        material.organization = organization
        material.save()
        return redirect("catalog:material_detail", material_id=material.pk)
    return render(
        request,
        "catalog/material_form.html",
        {"form": form, "title": "Alta de materia prima"},
    )


@require_organization_profiles(OrganizationMembership.Profile.RESPONSABLE)
def material_update(request, material_id):
    material = get_object_or_404(
        _materials_for_membership(request).filter(is_active=True), pk=material_id
    )
    form = RawMaterialUpdateForm(request.POST or None, instance=material)
    if request.method == "POST" and form.is_valid():
        material = form.save(commit=False)
        material.save(update_fields=form.Meta.fields)
        return redirect("catalog:material_detail", material_id=material.pk)
    return render(
        request,
        "catalog/material_form.html",
        {"form": form, "title": "Editar materia prima", "material": material},
    )


@require_organization_profiles(OrganizationMembership.Profile.RESPONSABLE)
@require_POST
def material_deactivate(request, material_id):
    material = get_object_or_404(
        _materials_for_membership(request).filter(is_active=True), pk=material_id
    )
    material.is_active = False
    material.save(update_fields=["is_active"])
    return redirect("catalog:material_list")


@require_organization_profiles(OrganizationMembership.Profile.RESPONSABLE)
def presentation_create(request, material_id):
    material = get_object_or_404(
        _materials_for_membership(request).filter(is_active=True), pk=material_id
    )
    form = CommercialPresentationForm(request.POST or None, material=material)
    if request.method == "POST" and form.is_valid():
        presentation = form.save(commit=False)
        presentation.material = material
        presentation.save()
        return redirect("catalog:material_detail", material_id=material.pk)
    return render(
        request,
        "catalog/presentation_form.html",
        {"form": form, "title": "Añadir presentación", "material": material},
    )


@require_organization_profiles(OrganizationMembership.Profile.RESPONSABLE)
def presentation_update(request, material_id, presentation_id):
    material = get_object_or_404(
        _materials_for_membership(request).filter(is_active=True), pk=material_id
    )
    presentation = get_object_or_404(
        _presentations_for_material(material).filter(is_active=True), pk=presentation_id
    )
    form = CommercialPresentationForm(
        request.POST or None,
        instance=presentation,
        material=material,
    )
    if request.method == "POST" and form.is_valid():
        presentation = form.save(commit=False)
        presentation.save(update_fields=form.Meta.fields)
        return redirect("catalog:material_detail", material_id=material.pk)
    return render(
        request,
        "catalog/presentation_form.html",
        {
            "form": form,
            "title": "Editar presentación",
            "material": material,
            "presentation": presentation,
        },
    )


@require_organization_profiles(OrganizationMembership.Profile.RESPONSABLE)
@require_POST
def presentation_deactivate(request, material_id, presentation_id):
    material = get_object_or_404(
        _materials_for_membership(request).filter(is_active=True), pk=material_id
    )
    presentation = get_object_or_404(
        _presentations_for_material(material).filter(is_active=True), pk=presentation_id
    )
    presentation.is_active = False
    presentation.save(update_fields=["is_active"])
    return redirect("catalog:material_detail", material_id=material.pk)
