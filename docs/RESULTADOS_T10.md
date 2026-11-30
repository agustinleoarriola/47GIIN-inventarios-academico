# T10 (PB-024) — precisión decimal y conversión de unidades

**Fecha de implementación y verificación:** 30/11/2026.  
**Issue:** [#10 — conversión Decimal/NUMERIC](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/10).  
**Estado:** submodelo, migración y pruebas ejecutados; revisión del estudiante pendiente. Issue abierta.  
**Trazabilidad:** HU-I1-02 → PB-024 → issue #10 → PT-I1-07, PT-I1-08 y PT-I1-09.

## Implementación acotada

- `Unit`: código, nombre, dimensión, factor decimal hacia la unidad base e indicador de base.
- `MeasuredQuantity`: cantidad de demostración persistida con FK a `Unit`; no es un producto, presentación comercial ni pantalla de catálogo.
- Migración `units.0001_initial`: crea las tablas y carga ml, L, g y unidad con factores exactos.
- `convert_quantity`: solo acepta `Decimal`, rechaza dimensiones distintas y usa aritmética decimal de precisión alta con señal `Inexact` atrapada. No usa `float` ni redondea resultados intermedios.
- El servicio de conversión rechaza resultados no representables con `NonRepresentableQuantity`; `ExactDecimalField` impide la conversión silenciosa a la escala de seis decimales antes de escribir cantidades/factores mediante el ORM. Las restricciones PostgreSQL mantienen factores positivos y una unidad base por dimensión.

`MeasuredQuantity` se conserva como fixture técnico de persistencia decimal; T9 incorpora `CommercialPresentation` con la misma validación estricta de escala. La consulta del catálogo y las presentaciones comerciales se documentan en `RESULTADOS_T9.md`.

## Precisión y escala

| Campo | Django | PostgreSQL | Justificación |
|---|---|---|---|
| Factor a unidad base | `DecimalField(max_digits=24, decimal_places=12)` | `NUMERIC(24,12)` | Exactitud decimal para los factores definidos; 12 posiciones fraccionarias permiten futuras escalas de conversión en el diseño I1. |
| Cantidad persistida | `DecimalField(max_digits=24, decimal_places=6)` | `NUMERIC(24,6)` | 18 cifras enteras y 6 decimales; cubre las cantidades de I1 y limita la precisión persistida de forma explícita. |

Las escalas son una decisión de I1, no la precisión definitiva de todos los movimientos o presentaciones del sistema. La conversión solo devuelve un resultado si es exactamente representable con seis decimales. Por ejemplo, `1 ml → una unidad de 3 ml` daría un decimal periódico y se rechaza; no se trunca a 0,333333 ni se redondea.

## Resultados observados

La ejecución usó un entorno virtual temporal con Python 3.12.14, Django 5.2.19, Psycopg 3.3.9 y pgserver 0.1.4, que incluye PostgreSQL 16.2. Debido a que el entorno bloqueó la creación de sockets Unix, PostgreSQL se inició escuchando únicamente por TCP en `127.0.0.1`. No se usó SQLite.

| Comprobación | Resultado real |
|---|---|
| `makemigrations --check --dry-run` | No changes detected. |
| `migrate` sobre base vacía | 20 filas en `django_migrations`: 18 migraciones estándar, `access.0001_initial` y `units.0001_initial`. |
| Datos tras migrar | ml (volumen, 1), L (volumen, 1000), g (masa, 1), unidad (conteo, 1); factores recuperados como `Decimal`. |
| `manage.py check` | 0 incidencias. |
| `test apps.access apps.units` | 16 pruebas superadas: las 8 de T6 y 8 de unidades/precisión. |
| PT-I1-07 | `0.700000 L → 700.000000 ml`; la cantidad se guardó y recuperó como `0.700000`. |
| PT-I1-08 | `0.050000 L → 50.000000 ml`; la cantidad se guardó y recuperó como `0.050000`. |
| PT-I1-09 | Se comprobó valor recuperado exacto y tipo `numeric` mediante `information_schema.columns` y `pg_typeof(amount)`; el factor también se recuperó exacto como `numeric`. |
| Regresión T6 | Las 8 pruebas de login, permisos, sesión y membresía inactiva volvieron a pasar. |

Las pruebas del runner crean una base temporal PostgreSQL y la eliminan al terminar. Los valores se compararon como `Decimal`, no como texto mostrado ni como valores de coma flotante.

## Diferencias y límites

- PostgreSQL probado: **16.2** mediante pgserver 0.1.4. No se ejecutó Docker Compose con la imagen prevista `postgres:17.12-bookworm`; esa validación queda pendiente.
- La configuración del entorno de prueba usó TCP local porque las restricciones del entorno impidieron sockets Unix.
- PB-024 de alcance integral y PB-007 siguen abiertos; esta entrega cubre las equivalencias iniciales y el submodelo de unidades de I1.
- No se registran horas trabajadas. La issue #10 permanece abierta hasta revisión y aceptación del estudiante.

## Archivos técnicos

- `apps/units/models.py`: unidad y cantidad decimal de demostración.
- `apps/units/services.py`: conversión exacta y rechazo de resultados no representables.
- `apps/units/migrations/0001_initial.py`: esquema y datos iniciales de unidades.
- `apps/units/tests.py`: PT-I1-07/08/09 y restricciones de precisión.
- [Diseño T8 de unidades](DISEÑO_UNIDADES_I1.md), [plan de pruebas](PRUEBAS_I1.md) y [matriz de trazabilidad](TRAZABILIDAD_Y_CALIDAD_I1.md).


## Revisión independiente y refuerzo de escritura decimal

El tutor principal comunicó que revisó el diseño y ejecutó independientemente el 30/11/2026 las 16 pruebas entonces existentes en PostgreSQL 16.2: 16/16 superadas, 20 migraciones en la base de pruebas, `manage.py check` sin incidencias, `makemigrations --check --dry-run` sin cambios y sin regresiones en las ocho pruebas de acceso. Esta ejecución pertenece al tutor principal y no a ChatGPT Work.

En la comprobación adicional del tutor, `MeasuredQuantity.objects.create(amount=Decimal("0.7000009"))` se recuperó como `Decimal("0.700001")`. Esto confirma que la escala `NUMERIC(24,6)` por sí sola redondea al escribir y no sustituye la validación previa. Se añadió `apps/units/fields.py::ExactDecimalField`, se aplicó mediante una migración y se cubrió el rechazo del mismo valor en `objects.create()`, `QuerySet.update()` y `bulk_create()`. Las presentaciones comerciales T9 usan este campo. La escritura SQL directa y cualquier ruta que evite la preparación estándar del campo ORM no quedan interceptadas por esta validación; ver los límites detallados en `RESULTADOS_T9.md`.

### Revalidación integrada tras T9

Sobre PostgreSQL 16.2 con pgserver 0.1.4 se ejecutaron de nuevo `makemigrations --check --dry-run` (sin cambios), `migrate` (22 filas de migración aplicadas en la base local), `manage.py check` (0 incidencias), `seed_i1_demo`, `seed_i1_catalog` y `python manage.py test apps.access apps.units apps.catalog -v 1` (29/29 pruebas superadas). La consulta SQL confirmó que las presentaciones `0.700000 L` y `0.050000 L` se almacenan con tipo PostgreSQL `numeric`. Esta ejecución incluye las ocho pruebas de acceso de T6. Docker Compose/PostgreSQL 17.12 continúa pendiente.
