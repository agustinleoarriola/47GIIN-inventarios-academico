from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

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
        materials = list(RawMaterial.objects.select_for_update().filter(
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
