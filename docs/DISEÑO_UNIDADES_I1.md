# Diseño de unidades y reglas de conversión — I1

**Fecha:** 30/11/2026.  
**Trazabilidad:** HU-I1-02 → PB-007 → [issue #8](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/8).  
**Estado:** diseño acotado para I1; PB-007 integral y catálogo comercial siguen abiertos.

## Magnitudes y unidades

Las unidades base para el submodelo son mililitro (`ml`) para volumen, gramo (`g`) para masa y `unidad` para conteo. Se incorpora litro (`L`) como unidad de presentación necesaria para los dos ejemplos de HU-I1-02. No se añaden equivalencias comerciales adicionales ni catálogos de productos.

| Código | Magnitud | Base | Factor hacia la unidad base | Conversión I1 |
|---|---|---:|---:|---|
| `ml` | Volumen | Sí | 1 ml | Unidad base |
| `L` | Volumen | No | 1000 ml por L | 1 L = 1000 ml |
| `g` | Masa | Sí | 1 g | Unidad base |
| `unidad` | Conteo | Sí | 1 unidad | Unidad base |

## Compatibilidad y fórmula

Solo se convierten unidades con la misma magnitud. En este alcance, `L ↔ ml` es compatible; masa solo dispone de `g`, y conteo solo de `unidad`. Volumen, masa y conteo son incompatibles entre sí. No se transforma una masa en volumen ni una cantidad en masa por coincidencia numérica.

La conversión usa factores decimales hacia base:

`cantidad_destino = cantidad_origen × factor_origen_a_base ÷ factor_destino_a_base`

La implementación debe usar `Decimal`, mantener suficiente precisión de cálculo, y comprobar que el resultado cabe **exactamente** en la escala persistida. Si no puede representarse sin pérdida, la operación debe rechazarse en vez de redondear.

## Equivalencias de aceptación

- `0,7 L × 1000 ml/L = 700 ml`
- `0,05 L × 1000 ml/L = 50 ml`

Los ejemplos utilizan cantidades ficticias y no describen productos o procesos de un establecimiento real.

## Persistencia propuesta

| Dato | Almacenamiento propuesto | Motivo |
|---|---|---|
| Unidad | Código único, nombre, magnitud, factor a unidad base, indicador de unidad base | Evita repetir símbolos/factores en cada cantidad y hace explícita la magnitud. |
| Cantidad de origen | Cantidad decimal más FK a unidad | La cifra sin su unidad no tiene interpretación. La unidad queda normalizada por FK. |
| Factor | `DecimalField(24, 12)` → PostgreSQL `NUMERIC(24,12)` | 12 decimales preservan exactamente los factores iniciales; las columnas no usan coma flotante binaria. |
| Cantidad persistida | `DecimalField(24, 6)` → PostgreSQL `NUMERIC(24,6)` | Hasta 18 cifras enteras y 6 fraccionarias para el submodelo de I1. La escala admite las cantidades requeridas y rechaza valores que perderían precisión. |
| Resultado convertido | No se duplica como dato de catálogo; se calcula desde cantidad y factores | Evita inconsistencias entre resultado almacenado y unidades/factores fuente. La evidencia de T10 persiste una cantidad de muestra técnica, no un producto. |

La propuesta de `NUMERIC(24,6)` es una decisión de precisión para I1 y debe revisarse con el conjunto completo de presentaciones y movimientos antes del modelo integral. No equivale a aprobar el esquema definitivo de PB-007/PB-024.

## Alcance y exclusiones

Este documento cubre las reglas y el submodelo mínimo de unidades para I1. No define unidades comerciales completas, proveedores, materias primas, presentaciones comerciales ni pantalla de catálogo. Esa consulta corresponde a T9; el diseño integral de PB-007 permanece abierto.

## Aceptación de T8

| Criterio de issue #8 | Resultado documental |
|---|---|
| Ejemplos `0,7 L = 700 ml` y `0,05 L = 50 ml` | Definidos con factores explícitos. |
| Qué se guarda y en qué unidad | Unidad con magnitud/factor; cantidad junto con FK a su unidad. |
| El diseño integral de unidades comerciales permanece abierto | Declarado como exclusión; PB-007 sigue parcial. |

