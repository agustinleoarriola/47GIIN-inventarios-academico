from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST, require_safe

from apps.access.authorization import membership_for_organization, require_profile
from apps.access.models import OrganizationMembership
from .models import ReplenishmentRequest
from .reviews import review_alert
from .services import review_request

Profile = OrganizationMembership.Profile


@login_required
@require_safe
def overview(request, organization_id):
    member = membership_for_organization(request, organization_id)
    require_profile(member, Profile.RESPONSABLE, Profile.ADMINISTRACION)
    rows = ReplenishmentRequest.objects.filter(organization=member.organization).select_related(
        "material", "reviewed_by"
    ).prefetch_related("events__actor", "events__consumption", "alerts__consumption", "alerts__review__reviewer")
    return render(request, "replenishment/overview.html", {
        "organization": member.organization, "rows": rows.order_by("-pk"), "manage": member.profile == Profile.RESPONSABLE,
    })


@login_required
@require_POST
def decide_request(request, organization_id, pk):
    member = membership_for_organization(request, organization_id)
    require_profile(member, Profile.RESPONSABLE)
    get_object_or_404(ReplenishmentRequest, pk=pk, organization=member.organization)
    try:
        review_request(organization_id=organization_id, request_id=pk, actor=request.user, status=request.POST.get("status"))
    except ValidationError as error:
        return HttpResponseBadRequest(error.messages[0], content_type="text/plain")
    return redirect("replenishment:overview", organization_id)


@login_required
@require_POST
def decide_alert(request, organization_id, pk):
    member = membership_for_organization(request, organization_id)
    require_profile(member, Profile.RESPONSABLE)
    try:
        review_alert(organization_id=organization_id, alert_id=pk, actor=request.user, decision=request.POST.get("decision"))
    except ValidationError as error:
        return HttpResponseBadRequest(error.messages[0], content_type="text/plain")
    return redirect("replenishment:overview", organization_id)
