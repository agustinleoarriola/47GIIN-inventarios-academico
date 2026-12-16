"""Autorización basada en la membresía activa de cada organización."""
from functools import wraps

from django.shortcuts import get_object_or_404
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from .models import OrganizationMembership


def require_organization_profiles(*profiles):
    allowed_profiles = {str(profile) for profile in profiles}

    def decorate(view_func):
        @login_required
        @wraps(view_func)
        def wrapped(request, *args, **kwargs):
            membership = (
                OrganizationMembership.objects.select_related("organization")
                .filter(
                    user=request.user,
                    organization__code=settings.I1_DEMO_ORGANIZATION_CODE,
                    organization__is_active=True,
                    is_active=True,
                )
                .first()
            )
            if membership is None or membership.profile not in allowed_profiles:
                raise PermissionDenied
            request.organization_membership = membership
            return view_func(request, *args, **kwargs)

        return wrapped

    return decorate


def membership_for_organization(request, organization_id):
    """Resolve and expose the active organization membership for this request."""
    membership = get_object_or_404(
        OrganizationMembership.objects.select_related("organization"),
        user=request.user,
        is_active=True,
        organization__is_active=True,
        organization_id=organization_id,
    )
    request.organization_membership = membership
    return membership


def require_profile(membership, *profiles):
    if membership.profile not in profiles:
        raise PermissionDenied
