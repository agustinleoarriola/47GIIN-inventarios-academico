"""Conversión decimal exacta hacia la unidad base de una dimensión."""
from decimal import Decimal, Inexact, InvalidOperation, localcontext

from .exceptions import IncompatibleDimensions, NonRepresentableQuantity, UnknownUnit
from .models import Unit

QUANTITY_MAX_DIGITS = 24
QUANTITY_DECIMAL_PLACES = 6
QUANTITY_QUANTUM = Decimal("0.000001")
MAX_ABSOLUTE_QUANTITY = Decimal("1000000000000000000")
ARITHMETIC_PRECISION = 80


def _resolve_unit(unit):
    if isinstance(unit, Unit):
        return unit
    try:
        return Unit.objects.get(code=unit)
    except (Unit.DoesNotExist, TypeError, ValueError) as exc:
        raise UnknownUnit(f"Unidad desconocida: {unit!r}") from exc


def _quantize_exact(value):
    try:
        with localcontext() as context:
            context.prec = ARITHMETIC_PRECISION
            context.traps[Inexact] = True
            quantized = value.quantize(QUANTITY_QUANTUM)
    except (Inexact, InvalidOperation) as exc:
        raise NonRepresentableQuantity(
            f"{value} no puede representarse exactamente con "
            f"{QUANTITY_DECIMAL_PLACES} decimales."
        ) from exc
    if quantized.copy_abs() >= MAX_ABSOLUTE_QUANTITY:
        raise NonRepresentableQuantity(
            f"{value} excede el límite de {QUANTITY_MAX_DIGITS} dígitos."
        )
    return quantized


def convert_quantity(amount: Decimal, source_unit, target_unit) -> Decimal:
    """Convierte entre unidades de la misma dimensión sin redondear.

    Los resultados que no caben exactamente en seis decimales, la escala
    elegida para cantidades persistidas, se rechazan explícitamente.
    """
    if not isinstance(amount, Decimal):
        raise TypeError("amount debe ser Decimal; no se aceptan float ni strings.")
    if not amount.is_finite():
        raise ValueError("amount debe ser un Decimal finito.")

    source = _resolve_unit(source_unit)
    target = _resolve_unit(target_unit)
    if source.dimension != target.dimension:
        raise IncompatibleDimensions(
            f"No se puede convertir {source.code} ({source.dimension}) "
            f"a {target.code} ({target.dimension})."
        )

    _quantize_exact(amount)
    try:
        with localcontext() as context:
            context.prec = ARITHMETIC_PRECISION
            context.traps[Inexact] = True
            base_amount = amount * source.factor_to_base
            converted = base_amount / target.factor_to_base
    except (Inexact, InvalidOperation) as exc:
        raise NonRepresentableQuantity(
            "La conversión no tiene una representación decimal finita exacta."
        ) from exc
    return _quantize_exact(converted)
