"""Formularios del CRUD de recetas; todos limitan sus opciones al tenant."""
from decimal import Decimal

from django import forms
from django.db.models import Q

from apps.catalog.models import RawMaterial
from apps.units.exceptions import UnitConversionError
from apps.units.models import Unit
from apps.units.services import convert_quantity

from .models import Recipe, RecipeIngredient


class RecipeForm(forms.ModelForm):
    class Meta:
        model = Recipe
        fields = ("code", "name")

    def __init__(self, *args, organization, **kwargs):
        self.organization = organization
        super().__init__(*args, **kwargs)
        self.instance.organization = organization

    def clean_code(self):
        code = self.cleaned_data["code"]
        duplicates = Recipe.objects.filter(organization=self.organization, code=code)
        if self.instance.pk:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise forms.ValidationError("Ya existe una receta con ese código en esta organización.")
        return code

    def save(self, commit=True):
        recipe = super().save(commit=False)
        recipe.organization = self.organization
        if commit:
            recipe.save()
        return recipe


class RecipeIngredientForm(forms.ModelForm):
    quantity = forms.DecimalField(
        max_digits=24,
        decimal_places=6,
        min_value=Decimal("0.000001"),
        help_text="Cantidad positiva, exacta y representable con hasta seis decimales.",
    )

    class Meta:
        model = RecipeIngredient
        fields = ("raw_material", "quantity", "unit")

    def __init__(self, *args, organization, recipe, **kwargs):
        self.organization = organization
        self.recipe = recipe
        super().__init__(*args, **kwargs)
        self.instance.recipe = recipe
        materials = RawMaterial.objects.filter(
            organization=organization, is_active=True
        ).select_related("base_unit")
        # A historical inactive association remains editable without changing it.
        if self.instance.pk:
            materials = RawMaterial.objects.filter(
                organization=organization,
            ).filter(
                Q(is_active=True) | Q(pk=self.instance.raw_material_id)
            ).select_related("base_unit")
        self.fields["raw_material"].queryset = materials
        # Keep the form usable before a material has been selected; clean()
        # enforces dimensional compatibility on the submitted pair.
        self.fields["unit"].queryset = Unit.objects.all()

    def clean(self):
        cleaned = super().clean()
        material = cleaned.get("raw_material")
        unit = cleaned.get("unit")
        quantity = cleaned.get("quantity")
        if material and material.organization_id != self.organization.pk:
            self.add_error("raw_material", "La materia prima debe pertenecer a esta organización.")
        if material:
            duplicates = RecipeIngredient.objects.filter(
                recipe=self.recipe, raw_material=material
            )
            if self.instance.pk:
                duplicates = duplicates.exclude(pk=self.instance.pk)
            if duplicates.exists():
                self.add_error(
                    "raw_material",
                    "Esta materia prima ya está incluida en la receta.",
                )
        if material and unit and unit.dimension != material.base_unit.dimension:
            self.add_error("unit", "La unidad debe tener una magnitud compatible con la materia prima.")
        if material and unit and quantity is not None:
            if quantity <= 0:
                self.add_error("quantity", "La cantidad debe ser positiva.")
            elif isinstance(quantity, Decimal) and quantity.is_finite():
                try:
                    convert_quantity(quantity, unit, material.base_unit)
                except (UnitConversionError, TypeError, ValueError) as exc:
                    self.add_error(
                        "quantity",
                        f"La equivalencia debe ser exacta y representable: {exc}",
                    )
        return cleaned

    def save(self, commit=True):
        ingredient = super().save(commit=False)
        ingredient.recipe = self.recipe
        if commit:
            ingredient.save()
        return ingredient
