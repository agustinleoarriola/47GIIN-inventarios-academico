from django.conf import settings


def navigation_context(request):
    membership = getattr(request, "organization_membership", None)
    if membership is None and getattr(request.user, "is_authenticated", False):
        match = getattr(request, "resolver_match", None)
        organization_id = match.kwargs.get("organization_id") if match else None
        if organization_id is not None:
            from .models import OrganizationMembership
            membership = OrganizationMembership.objects.select_related("organization").filter(
                user=request.user,
                organization_id=organization_id,
                is_active=True,
                organization__is_active=True,
            ).first()
    return {
        "navigation_membership": membership,
        "demo_organization_code": settings.I1_DEMO_ORGANIZATION_CODE,
    }
