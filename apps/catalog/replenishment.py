"""Consulta y configuración de reposición en la organización seleccionada."""
from django import forms
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_safe

from apps.access.authorization import membership_for_organization, require_profile
from apps.access.models import OrganizationMembership
from .models import CommercialPresentation, RawMaterial, Supplier

MANAGER = OrganizationMembership.Profile.RESPONSABLE
READERS = (MANAGER, OrganizationMembership.Profile.ADMINISTRACION)
DETAIL = "catalog:replenishment_detail"


class ThresholdForm(forms.ModelForm):
    class Meta:
        model = RawMaterial
        fields = ("minimum_stock", "target_stock", "replenishment_presentation")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["replenishment_presentation"].queryset = self.instance.presentations.filter(is_active=True)


class SupplierAssignmentForm(forms.ModelForm):
    class Meta:
        model = CommercialPresentation
        fields = ("supplier",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["supplier"].queryset = Supplier.objects.filter(
            Q(is_active=True) | Q(pk=self.instance.supplier_id),
            organization_id=self.instance.material.organization_id,
        )


@login_required
@require_safe
def replenishment_list(request, organization_id):
    member = membership_for_organization(request, organization_id)
    require_profile(member, *READERS)
    return render(request, "catalog/replenishment_list.html", {
        "organization": member.organization, "materials": member.organization.raw_materials.all(),
    })


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
@transaction.atomic
def replenishment_detail(request, organization_id, pk):
    member = membership_for_organization(request, organization_id)
    require_profile(member, *READERS)
    materials = RawMaterial.objects.filter(organization=member.organization)
    writing = request.method == "POST"
    if writing:
        require_profile(member, MANAGER)
        materials = materials.select_for_update().filter(is_active=True)
    material = get_object_or_404(materials, pk=pk)
    form = ThresholdForm(request.POST if writing else None, instance=material)
    if writing and form.is_valid():
        try:
            material.save(update_fields=form.Meta.fields)
        except ValidationError as error:
            form.add_error(None, error.messages[0])
        else:
            return redirect(DETAIL, organization_id, pk)
    if writing:
        material.refresh_from_db()
    return render(request, "catalog/replenishment_detail.html", {
        "material": material, "form": form, "can_manage": member.profile == MANAGER and material.is_active,
        "presentations": material.presentations.select_related("supplier"),
    })


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
@transaction.atomic
def assign_supplier(request, organization_id, pk):
    member = membership_for_organization(request, organization_id)
    require_profile(member, MANAGER)
    presentation = get_object_or_404(
        CommercialPresentation.objects.select_for_update(),
        pk=pk, material__organization=member.organization, material__is_active=True, is_active=True,
    )
    writing = request.method == "POST"
    form = SupplierAssignmentForm(request.POST if writing else None, instance=presentation)
    if writing and form.is_valid():
        try:
            presentation.save(update_fields=["supplier"])
        except ValidationError as error:
            form.add_error("supplier", error.messages[0])
        else:
            return redirect(DETAIL, organization_id, presentation.material_id)
    return render(request, "catalog/supplier_assignment.html", {"presentation": presentation, "form": form})
