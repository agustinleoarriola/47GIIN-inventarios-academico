"""Decimal field que impide que la escala NUMERIC redondee entradas ORM."""
from decimal import Decimal, InvalidOperation, localcontext

from django.core.exceptions import ValidationError
from django.db import models


class ExactDecimalField(models.DecimalField):
    """DecimalField estricto: solo prepara valores exactamente representables."""

    default_error_messages = {
        "float": "No se aceptan valores float; use Decimal.",
        "finite": "El valor decimal debe ser finito.",
        "scale": "El valor no se representa exactamente con %(places)s decimales.",
    }

    def to_python(self, value):
        if isinstance(value, float):
            raise ValidationError(self.error_messages["float"], code="float")
        converted = super().to_python(value)
        if converted is None:
            return None
        if not converted.is_finite():
            raise ValidationError(self.error_messages["finite"], code="finite")
        quantum = Decimal(1).scaleb(-self.decimal_places)
        try:
            with localcontext() as context:
                context.prec = max(50, self.max_digits + self.decimal_places + 4)
                represented = converted.quantize(quantum)
        except InvalidOperation as exc:
            raise ValidationError(
                self.error_messages["scale"],
                code="scale",
                params={"places": self.decimal_places},
            ) from exc
        if represented != converted:
            raise ValidationError(
                self.error_messages["scale"],
                code="scale",
                params={"places": self.decimal_places},
            )
        return converted
