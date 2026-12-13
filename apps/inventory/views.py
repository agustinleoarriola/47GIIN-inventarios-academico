from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render
from django.views.decorators.http import require_safe

from apps.access.authorization import membership_for_organization, require_profile
from apps.access.models import OrganizationMembership
from apps.catalog.models import RawMaterial
from .models import InventoryMovement

READ_PROFILES = (OrganizationMembership.Profile.RESPONSABLE, OrganizationMembership.Profile.ADMINISTRACION)
REPORT_ZONE = ZoneInfo("Europe/Madrid")

@login_required
@require_safe
def movement_report(request, organization_id):
    member = membership_for_organization(request, organization_id)
    require_profile(member, *READ_PROFILES)
    material_id = request.GET.get("material", "").strip()
    start_value = request.GET.get("desde", "").strip()
    end_value = request.GET.get("hasta", "").strip()
    errors = []
    materials = RawMaterial.objects.filter(organization=member.organization).order_by("name", "pk")
    rows = InventoryMovement.objects.filter(organization=member.organization).select_related("raw_material", "unit", "actor")
    selected = None
    if material_id:
        try:
            selected = materials.filter(pk=int(material_id)).first()
        except (TypeError, ValueError):
            selected = None
        if selected is None:
            raise PermissionDenied
        rows = rows.filter(raw_material=selected)
    def boundary(value, label, inclusive_end=False):
        if not value:
            return None
        try:
            parsed = datetime.strptime(value, "%Y-%m-%d").date()
            if inclusive_end:
                parsed += timedelta(days=1)
            return datetime.combine(parsed, time.min, tzinfo=REPORT_ZONE)
        except (TypeError, ValueError, OverflowError):
            errors.append(f"La fecha {label} no es válida.")
            return None
    start = boundary(start_value, "inicial")
    end = boundary(end_value, "final", inclusive_end=True)
    if start and end and start > end:
        errors.append("La fecha inicial no puede ser posterior a la final.")
    if errors:
        return render(request, "inventory/movement_report.html", {
            "organization": member.organization, "materials": materials, "selected": selected,
            "desde": start_value, "hasta": end_value, "movements": [], "errors": errors,
        }, status=400)
    if start:
        rows = rows.filter(occurred_at__gte=start)
    if end:
        rows = rows.filter(occurred_at__lt=end)
    return render(request, "inventory/movement_report.html", {
        "organization": member.organization, "materials": materials, "selected": selected,
        "desde": start_value, "hasta": end_value, "movements": rows.order_by("-occurred_at", "-pk"), "errors": [],
    })
