from datetime import datetime, time, timedelta

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_safe

from apps.access.authorization import membership_for_organization, require_profile
from apps.access.models import OrganizationMembership
from apps.catalog.models import RawMaterial
from .models import InventoryMovement

READ_PROFILES = (OrganizationMembership.Profile.RESPONSABLE, OrganizationMembership.Profile.ADMINISTRACION)

@login_required
@require_safe
def movement_report(request, organization_id):
    member = membership_for_organization(request, organization_id)
    require_profile(member, *READ_PROFILES)
    material_id = request.GET.get("material", "").strip()
    start_value = request.GET.get("desde", "").strip()
    end_value = request.GET.get("hasta", "").strip()
    materials = RawMaterial.objects.filter(organization=member.organization).order_by("name", "pk")
    rows = InventoryMovement.objects.filter(organization=member.organization).select_related("raw_material", "unit", "actor")
    selected = None
    if material_id:
        selected = materials.filter(pk=material_id).first()
        if selected is None:
            raise PermissionDenied
        rows = rows.filter(raw_material=selected)
    start = end = None
    try:
        if start_value:
            start = datetime.combine(datetime.strptime(start_value, "%Y-%m-%d").date(), time.min)
            start = timezone.make_aware(start)
        if end_value:
            end = datetime.combine(datetime.strptime(end_value, "%Y-%m-%d").date() + timedelta(days=1), time.min)
            end = timezone.make_aware(end)
    except ValueError:
        start = end = None
    if start and end and start > end:
        start = end = None
    if start:
        rows = rows.filter(occurred_at__gte=start)
    if end:
        rows = rows.filter(occurred_at__lt=end)
    return render(request, "inventory/movement_report.html", {
        "organization": member.organization, "materials": materials, "selected": selected,
        "desde": start_value, "hasta": end_value,
        "movements": rows.order_by("-occurred_at", "-pk"),
    })
