"""Formularios del catálogo; el responsable solo edita datos de su organización."""
from decimal import Decimal

from django import forms

from apps.units.exceptions import UnitConversionError
from apps.units.models import Unit
from apps.units.services import convert_quantity

from .models import CommercialPresentation, RawMaterial


class RawMaterialCreateForm(forms.ModelForm):
    class Meta:
        model = RawMaterial
        fields = ("code", "name", "base_unit")

    def __init__(self, *args, organization, **kwargs):
        self.organization = organization
        super().__init__(*args, **kwargs)
        self.instance.organization = organization
        self.fields["base_unit"].queryset = Unit.objects.filter(is_base=True)
        self.fields["base_unit"].error_messages["invalid_choice"] = (
            "La unidad base debe ser una unidad canónica (is_base=True)."
        )

    def clean_base_unit(self):
        unit = self.cleaned_data["base_unit"]
        if not unit.is_base:
            raise forms.ValidationError("Selecciona una unidad canónica para usarla como unidad base.")
        return unit

    def clean_code(self):
        code = self.cleaned_data["code"]
        if RawMaterial.objects.filter(organization=self.organization, code=code).exists():
            raise forms.ValidationError("Ya existe una materia prima con ese código en esta organización.")
        return code


class RawMaterialUpdateForm(forms.ModelForm):
    """La unidad base no se expone en edición para evitar reinterpretar datos."""

    class Meta:
        model = RawMaterial
        fields = ("code", "name")

    def clean_code(self):
        code = self.cleaned_data["code"]
        if RawMaterial.objects.filter(
            organization=self.instance.organization, code=code
        ).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Ya existe una materia prima con ese código en esta organización.")
        return code


class CommercialPresentationForm(forms.ModelForm):
    package_quantity = forms.DecimalField(
        max_digits=24,
        decimal_places=6,
        min_value=Decimal("0.000001"),
        help_text="Cantidad positiva, representable exactamente con hasta seis decimales.",
    )

    class Meta:
        model = CommercialPresentation
        fields = ("code", "name", "package_quantity", "package_unit")

    def __init__(self, *args, material, **kwargs):
        self.material = material
        super().__init__(*args, **kwargs)
        self.instance.material = material
        self.fields["package_unit"].queryset = Unit.objects.all()

    def clean_package_quantity(self):
        quantity = self.cleaned_data["package_quantity"]
        # Django's form DecimalField rejects excess scale; retain an explicit
        # guard before the model's ExactDecimalField validates persistence.
        if not isinstance(quantity, Decimal) or not quantity.is_finite():
            raise forms.ValidationError("Introduce una cantidad decimal finita.")
        if quantity <= 0:
            raise forms.ValidationError("La cantidad debe ser positiva.")
        return quantity

    def clean(self):
        cleaned = super().clean()
        package_unit = cleaned.get("package_unit")
        if package_unit and package_unit.dimension != self.material.base_unit.dimension:
            self.add_error(
                "package_unit",
                "La unidad comercial y la unidad base deben pertenecer a la misma magnitud.",
            )
        code = cleaned.get("code")
        if code and CommercialPresentation.objects.filter(
            material=self.material, code=code
        ).exclude(pk=self.instance.pk).exists():
            self.add_error("code", "Ya existe una presentación con ese código para esta materia prima.")
        quantity = cleaned.get("package_quantity")
        if package_unit and quantity and package_unit.dimension == self.material.base_unit.dimension:
            try:
                convert_quantity(quantity, package_unit, self.material.base_unit)
            except UnitConversionError as exc:
                self.add_error(
                    "package_quantity",
                    f"La equivalencia en la unidad base no puede representarse exactamente: {exc}",
                )
        return cleaned
