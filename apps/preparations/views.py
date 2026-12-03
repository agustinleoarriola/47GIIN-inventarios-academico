from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from apps.access.authorization import require_organization_profiles
from apps.access.models import OrganizationMembership
from .forms import PreparationForm
from .models import Preparation
from .services import register_preparation

@require_organization_profiles(OrganizationMembership.Profile.BARTENDER)
def preparation_create(request):
    organization = request.organization_membership.organization
    form = PreparationForm(request.POST or None, organization=organization)
    if request.method == "POST" and form.is_valid():
        try:
            preparation = register_preparation(
                organization=organization, recipe_id=form.cleaned_data["recipe"].pk,
                produced_quantity=form.cleaned_data["produced_quantity"], actor=request.user,
                idempotency_key=form.cleaned_data["idempotency_key"],
            )
        except ValidationError as exc:
            form.add_error(None, getattr(exc, "messages", [str(exc)]))
        else:
            return redirect("preparations:detail", preparation_id=preparation.pk)
    return render(request, "preparations/form.html", {"form": form})

@require_organization_profiles(OrganizationMembership.Profile.BARTENDER)
def preparation_detail(request, preparation_id):
    preparation = get_object_or_404(
        Preparation.objects.filter(organization=request.organization_membership.organization)
        .prefetch_related("consumptions__material", "consumptions__base_unit", "consumptions__movement"),
        pk=preparation_id,
    )
    return render(request, "preparations/detail.html", {"preparation": preparation})
