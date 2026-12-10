from django import forms
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from apps.access.authorization import membership_for_organization, require_profile
from apps.access.models import OrganizationMembership

from .models import Supplier


MANAGER = OrganizationMembership.Profile.RESPONSABLE
READERS = (MANAGER, OrganizationMembership.Profile.ADMINISTRACION)
DETAIL = "catalog:supplier_detail"


class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ("code", "name")
        labels = {"code": "Código", "name": "Nombre"}


def membership_for(request, organization_id, profiles):
    membership = membership_for_organization(request, organization_id)
    require_profile(membership, *profiles)
    return membership


@login_required
@require_safe
def supplier_list(request, organization_id):
    member = membership_for(request, organization_id, READERS)
    return render(request, "catalog/supplier_list.html", {
        "organization": member.organization, "can_manage": member.profile == MANAGER,
        "suppliers": Supplier.objects.filter(organization=member.organization),
    })


@login_required
@require_safe
def supplier_detail(request, organization_id, pk):
    member = membership_for(request, organization_id, READERS)
    supplier = get_object_or_404(Supplier, pk=pk, organization=member.organization)
    return render(request, "catalog/supplier_detail.html", {
        "supplier": supplier, "can_manage": member.profile == MANAGER,
    })


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def supplier_form(request, organization_id, pk=None):
    member = membership_for(request, organization_id, (MANAGER,))
    with transaction.atomic():
        supplier = Supplier(organization=member.organization)
        if pk is not None:
            supplier = get_object_or_404(Supplier.objects.select_for_update(), pk=pk,
                                         organization=member.organization, is_active=True)
        form = SupplierForm(request.POST if request.method == "POST" else None, instance=supplier)
        if request.method == "POST" and form.is_valid():
            try:
                with transaction.atomic():
                    form.save()
            except IntegrityError as error:
                if getattr(error.__cause__.diag, "constraint_name", None) != "uniq_supplier_code_org":
                    raise
                form.add_error("code", "Este código ya existe en la organización.")
            else:
                return redirect(DETAIL, organization_id, supplier.pk)
    return render(request, "catalog/supplier_form.html", {"form": form, "organization": member.organization})


@login_required
@require_POST
def supplier_deactivate(request, organization_id, pk):
    member = membership_for(request, organization_id, (MANAGER,))
    supplier = get_object_or_404(Supplier, pk=pk, organization=member.organization)
    Supplier.objects.filter(pk=supplier.pk).update(is_active=False)
    return redirect(DETAIL, organization_id, pk)
