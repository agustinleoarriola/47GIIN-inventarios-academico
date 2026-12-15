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
    start_date = None
    end_date = None
    try:
        if start_value:
            start_date = datetime.strptime(start_value, "%Y-%m-%d").date()
        if end_value:
            end_date = datetime.strptime(end_value, "%Y-%m-%d").date()
    except (TypeError, ValueError, OverflowError):
        errors.append("Una fecha no es válida.")
    if start_date and end_date and start_date > end_date:
        errors.append("La fecha inicial no puede ser posterior a la final.")
    start = boundary(start_value, "inicial") if start_date else None
    end = boundary(end_value, "final", inclusive_end=True) if end_date else None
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

from django.contrib.auth.decorators import login_required
from django.db import connection, transaction
from django.shortcuts import render
from django.views.decorators.http import require_safe
from apps.access.authorization import membership_for_organization, require_profile
from apps.access.models import OrganizationMembership
from apps.catalog.models import RawMaterial
from apps.replenishment.models import ReplenishmentRequest, Status
from .services import stock_balance

READ_PROFILES = (OrganizationMembership.Profile.RESPONSABLE, OrganizationMembership.Profile.ADMINISTRACION)

@login_required
@require_safe
def low_stock_report(request, organization_id):
    member = membership_for_organization(request, organization_id)
    require_profile(member, *READ_PROFILES)
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        materials = list(RawMaterial.objects.filter(
            organization=member.organization, is_active=True
        ).select_related("base_unit").order_by("name", "pk"))
        rows = []
        for material in materials:
            if material.replenishment_status != "Configurada":
                continue
            balance = stock_balance(organization=member.organization, material=material)
            if balance >= material.minimum_stock:
                continue
            request = None
            for status in (Status.PENDING, Status.APPROVED, Status.REJECTED):
                request = ReplenishmentRequest.objects.filter(
                    organization=member.organization, material=material, status=status
                ).order_by("-created_at", "-pk").first()
                if request:
                    break
            rows.append({"material": material, "balance": balance, "request": request})
    return render(request, "inventory/low_stock_report.html", {"organization": member.organization, "rows": rows})
