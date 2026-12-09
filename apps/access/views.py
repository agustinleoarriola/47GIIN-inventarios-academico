"""Vistas de acceso y gestión de organización de T18."""
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .authorization import require_organization_profiles
from .forms import OrganizationCreateForm, OrganizationUpdateForm
from .models import Organization, OrganizationMembership


@require_organization_profiles(
    OrganizationMembership.Profile.RESPONSABLE,
    OrganizationMembership.Profile.ADMINISTRACION,
)
def protected_test(request):
    return render(request, "access/protected_test.html", {"membership": request.organization_membership})


READ_PROFILES = {
    OrganizationMembership.Profile.RESPONSABLE,
    OrganizationMembership.Profile.ADMINISTRACION,
}


def _membership_for_organization(request, organization_id):
    """Resolve only an active organization reached through this user's membership."""
    return get_object_or_404(
        OrganizationMembership.objects.select_related("organization"),
        user=request.user,
        is_active=True,
        organization__is_active=True,
        organization_id=organization_id,
    )


def _require_profile(membership, *profiles):
    if membership.profile not in profiles:
        raise PermissionDenied


@login_required
def organization_list(request):
    memberships = OrganizationMembership.objects.select_related("organization").filter(
        user=request.user,
        is_active=True,
        organization__is_active=True,
        profile__in=READ_PROFILES,
    )
    organizations = [membership.organization for membership in memberships]
    if not organizations:
        raise PermissionDenied
    return render(request, "access/organization_list.html", {"organizations": organizations})


@login_required
def organization_detail(request, organization_id):
    membership = _membership_for_organization(request, organization_id)
    _require_profile(membership, *READ_PROFILES)
    return render(
        request,
        "access/organization_detail.html",
        {"organization": membership.organization, "membership": membership,
         "can_manage": membership.profile == OrganizationMembership.Profile.ADMINISTRACION},
    )


@login_required
@permission_required("access.create_organization", raise_exception=True)
def organization_create(request):
    form = OrganizationCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        organization = form.save(commit=False)
        organization.is_active = True
        organization.save()
        # Deliberately do not create a membership or assign a profile here.
        return render(
            request,
            "access/organization_form.html",
            {"form": OrganizationCreateForm(), "title": "Alta de organización",
             "created_organization": organization},
        )
    return render(request, "access/organization_form.html", {"form": form, "title": "Alta de organización"})


@login_required
def organization_update(request, organization_id):
    membership = _membership_for_organization(request, organization_id)
    _require_profile(membership, OrganizationMembership.Profile.ADMINISTRACION)
    organization = membership.organization
    form = OrganizationUpdateForm(request.POST or None, instance=organization)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("access:organization_detail", organization_id=organization.pk)
    return render(
        request,
        "access/organization_form.html",
        {"form": form, "title": "Editar organización", "organization": organization},
    )


@login_required
@require_POST
def organization_deactivate(request, organization_id):
    membership = _membership_for_organization(request, organization_id)
    _require_profile(membership, OrganizationMembership.Profile.ADMINISTRACION)
    organization = membership.organization
    organization.is_active = False
    organization.save(update_fields=["is_active"])
    return render(request, "access/organization_deactivated.html", {"organization": organization})

