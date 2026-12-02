"""CRUD de recetas limitado por membresía y organización en cada petición."""
from django.db import transaction
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.access.authorization import require_organization_profiles
from apps.access.models import OrganizationMembership

from .forms import RecipeForm, RecipeIngredientForm
from .models import Recipe, RecipeIngredient

_READ_PROFILES = (
    OrganizationMembership.Profile.RESPONSABLE,
    OrganizationMembership.Profile.ADMINISTRACION,
)


def _recipes(request):
    organization = request.organization_membership.organization
    return Recipe.objects.filter(
        organization=organization
    ).prefetch_related(Prefetch(
        "ingredients",
        queryset=RecipeIngredient.objects.filter(
            raw_material__organization=organization
        ).select_related("raw_material", "unit"),
    ))


def _can_manage(request):
    return request.organization_membership.profile == OrganizationMembership.Profile.RESPONSABLE


@require_organization_profiles(*_READ_PROFILES)
def recipe_list(request):
    return render(request, "recipes/recipe_list.html", {
        "recipes": _recipes(request).filter(is_active=True),
        "can_manage": _can_manage(request),
    })


@require_organization_profiles(*_READ_PROFILES)
def recipe_detail(request, recipe_id):
    recipe = get_object_or_404(_recipes(request), pk=recipe_id)
    return render(request, "recipes/recipe_detail.html", {
        "recipe": recipe,
        "can_manage": _can_manage(request) and recipe.is_active,
    })


@require_organization_profiles(OrganizationMembership.Profile.RESPONSABLE)
def recipe_create(request):
    organization = request.organization_membership.organization
    form = RecipeForm(request.POST or None, organization=organization)
    if request.method == "POST" and form.is_valid():
        recipe = form.save()
        return redirect("recipes:recipe_detail", recipe_id=recipe.pk)
    return render(request, "recipes/recipe_form.html", {"form": form, "title": "Alta de receta"})


@require_organization_profiles(OrganizationMembership.Profile.RESPONSABLE)
def recipe_update(request, recipe_id):
    recipe = get_object_or_404(_recipes(request).filter(is_active=True), pk=recipe_id)
    form = RecipeForm(request.POST or None, instance=recipe, organization=recipe.organization)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("recipes:recipe_detail", recipe_id=recipe.pk)
    return render(request, "recipes/recipe_form.html", {
        "form": form, "title": "Editar receta", "recipe": recipe,
    })


@require_organization_profiles(OrganizationMembership.Profile.RESPONSABLE)
@require_POST
def recipe_deactivate(request, recipe_id):
    recipe = get_object_or_404(_recipes(request).filter(is_active=True), pk=recipe_id)
    recipe.is_active = False
    recipe.save(update_fields=["is_active"])
    return redirect("recipes:recipe_list")


@require_organization_profiles(OrganizationMembership.Profile.RESPONSABLE)
def ingredient_create(request, recipe_id):
    recipe = get_object_or_404(_recipes(request).filter(is_active=True), pk=recipe_id)
    form = RecipeIngredientForm(
        request.POST or None,
        organization=recipe.organization,
        recipe=recipe,
    )
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            form.save()
        return redirect("recipes:recipe_detail", recipe_id=recipe.pk)
    return render(request, "recipes/ingredient_form.html", {
        "form": form, "title": "Añadir ingrediente", "recipe": recipe,
    })


@require_organization_profiles(OrganizationMembership.Profile.RESPONSABLE)
def ingredient_update(request, recipe_id, ingredient_id):
    recipe = get_object_or_404(_recipes(request).filter(is_active=True), pk=recipe_id)
    ingredient = get_object_or_404(
        RecipeIngredient.objects.filter(
            recipe=recipe,
            raw_material__organization=recipe.organization,
        ), pk=ingredient_id
    )
    form = RecipeIngredientForm(
        request.POST or None,
        instance=ingredient,
        organization=recipe.organization,
        recipe=recipe,
    )
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            form.save()
        return redirect("recipes:recipe_detail", recipe_id=recipe.pk)
    return render(request, "recipes/ingredient_form.html", {
        "form": form, "title": "Editar ingrediente", "recipe": recipe,
    })


@require_organization_profiles(OrganizationMembership.Profile.RESPONSABLE)
@require_POST
def ingredient_delete(request, recipe_id, ingredient_id):
    recipe = get_object_or_404(_recipes(request).filter(is_active=True), pk=recipe_id)
    ingredient = get_object_or_404(
        RecipeIngredient.objects.filter(
            recipe=recipe,
            raw_material__organization=recipe.organization,
        ), pk=ingredient_id
    )
    ingredient.delete()
    return redirect("recipes:recipe_detail", recipe_id=recipe.pk)
