class UnitConversionError(ValueError):
    """Base para errores de conversión de unidades."""


class IncompatibleDimensions(UnitConversionError):
    """Las unidades pertenecen a magnitudes distintas."""


class NonRepresentableQuantity(UnitConversionError):
    """El resultado no cabe exactamente en la escala NUMERIC definida."""


class UnknownUnit(UnitConversionError):
    """No se encontró el código de unidad solicitado."""
