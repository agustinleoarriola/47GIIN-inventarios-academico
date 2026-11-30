"""Vistas de demostración de HU-I1-01; no implementan catálogo."""
from django.shortcuts import render

from .authorization import require_organization_profiles
from .models import OrganizationMembership


@require_organization_profiles(
    OrganizationMembership.Profile.RESPONSABLE,
    OrganizationMembership.Profile.ADMINISTRACION,
)
def protected_test(request):
    return render(request, "access/protected_test.html", {"membership": request.organization_membership})

