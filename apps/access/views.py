"""Vistas de acceso y gestión de organización de T18."""
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST, require_safe

from .authorization import membership_for_organization, require_organization_profiles, require_profile
from .forms import OrganizationCreateForm, OrganizationUpdateForm
from .models import Organization, OrganizationMembership


def has_explicit_organization_create_permission(user):
    """Only a direct user-permission assignment grants the global capability.

    Django's has_perm() also grants permissions through groups and to
    superusers, so it is intentionally not used for this platform-level action.
    """
    if not getattr(user, "is_authenticated", False) or not getattr(user, "is_active", False):
        return False
    return user.user_permissions.filter(
        content_type__app_label="access",
        codename="create_organization",
    ).exists()


class ProjectLoginView(LoginView):
    """Route explicitly authorized platform users without memberships to T18 creation."""

    def get_default_redirect_url(self):
        bartender_membership = OrganizationMembership.objects.select_related("organization").filter(
            user=self.request.user,
            is_active=True,
            organization__is_active=True,
            profile=OrganizationMembership.Profile.BARTENDER,
            organization__code=settings.I1_DEMO_ORGANIZATION_CODE,
        ).first()
        if bartender_membership:
            return reverse("preparations:create")

        bartender_membership = OrganizationMembership.objects.select_related("organization").filter(
            user=self.request.user,
            is_active=True,
            organization__is_active=True,
            profile=OrganizationMembership.Profile.BARTENDER,
        ).order_by("organization__code").first()
        if bartender_membership:
            return reverse(
                "access:bartender_home",
                args=[bartender_membership.organization_id],
            )

        has_active_membership = OrganizationMembership.objects.filter(
            user=self.request.user,
            is_active=True,
            organization__is_active=True,
        ).exists()
        if (
            not has_active_membership
            and has_explicit_organization_create_permission(self.request.user)
        ):
            return reverse("access:organization_create")
        return super().get_default_redirect_url()


@require_organization_profiles(
    OrganizationMembership.Profile.RESPONSABLE,
    OrganizationMembership.Profile.ADMINISTRACION,
)
def protected_test(request):
    return render(
        request,
        "access/protected_test.html",
        {
            "membership": request.organization_membership,
            "can_create_organization": has_explicit_organization_create_permission(request.user),
        },
    )


@login_required
@require_safe
def bartender_home(request, organization_id):
    """Read-only landing page for a Bartender outside the legacy demo modules."""
    membership = membership_for_organization(request, organization_id)
    require_profile(membership, OrganizationMembership.Profile.BARTENDER)
    return render(
        request,
        "access/bartender_home.html",
        {"membership": membership},
    )


ORGANIZATION_FORM_TEMPLATE = "access/organization_form.html"

READ_PROFILES = {
    OrganizationMembership.Profile.RESPONSABLE,
    OrganizationMembership.Profile.ADMINISTRACION,
}


@login_required
@require_safe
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
    return render(
        request,
        "access/organization_list.html",
        {
            "organizations": organizations,
            "can_create_organization": has_explicit_organization_create_permission(request.user),
        },
    )


@login_required
@require_safe
def organization_detail(request, organization_id):
    membership = membership_for_organization(request, organization_id)
    require_profile(membership, *READ_PROFILES)
    return render(
        request,
        "access/organization_detail.html",
        {"organization": membership.organization, "membership": membership,
         "can_manage": membership.profile == OrganizationMembership.Profile.ADMINISTRACION},
    )


@login_required
def organization_create(request):
    if not has_explicit_organization_create_permission(request.user):
        raise PermissionDenied
    has_readable_organization = OrganizationMembership.objects.filter(
        user=request.user,
        is_active=True,
        organization__is_active=True,
        profile__in=READ_PROFILES,
    ).exists()
    form = OrganizationCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        organization = form.save(commit=False)
        organization.is_active = True
        organization.save()
        # Deliberately do not create a membership or assign a profile here.
        return render(
            request,
            ORGANIZATION_FORM_TEMPLATE,
            {
                "form": OrganizationCreateForm(),
                "title": "Alta de organización",
                "created_organization": organization,
                "can_access_organization_list": has_readable_organization,
            },
        )
    return render(
        request,
        ORGANIZATION_FORM_TEMPLATE,
        {
            "form": form,
            "title": "Alta de organización",
            "can_access_organization_list": has_readable_organization,
        },
    )


@login_required
def organization_update(request, organization_id):
    membership = membership_for_organization(request, organization_id)
    require_profile(membership, OrganizationMembership.Profile.ADMINISTRACION)
    organization = membership.organization
    form = OrganizationUpdateForm(request.POST or None, instance=organization)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("access:organization_detail", organization_id=organization.pk)
    return render(
        request,
        ORGANIZATION_FORM_TEMPLATE,
        {"form": form, "title": "Editar organización", "organization": organization},
    )


@login_required
@require_POST
def organization_deactivate(request, organization_id):
    membership = membership_for_organization(request, organization_id)
    require_profile(membership, OrganizationMembership.Profile.ADMINISTRACION)
    organization = membership.organization
    organization.is_active = False
    organization.save(update_fields=["is_active"])
    return render(request, "access/organization_deactivated.html", {"organization": organization})

