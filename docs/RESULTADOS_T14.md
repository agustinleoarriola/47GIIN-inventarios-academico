# Resultados de T14 — movimientos de inventario y stock inicial (PB-010/PB-026)

**Fecha de ejecución:** 02/12/2026.  
**Issue:** [#14 — T14, movimientos y stock inicial](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/14).  
**Historia:** HU-I2-03. **Rama:** `feat/t14-inventory-movements`, creada desde `main` integrado.  
**Estado:** implementación en revisión técnica; issue #14 abierta; T14 y HU-I2-03 en In Progress.  
**Estimación de planificación:** 2 h; es una previsión académica, no un registro de horas trabajadas.  
**Datos:** solo datos ficticios.

## Alcance implementado

- `InventoryMovement` relaciona organización, materia prima, cantidad firmada, unidad base, tipo, fecha, actor/etiqueta de actor y referencia de origen.
- Las entradas (`initial`, `in`) exigen cantidad positiva; las salidas (`out`) usan signo negativo; los ajustes admiten ambos signos. Cero no se permite.
- La cantidad usa `ExactDecimalField(24, 6)` y PostgreSQL `NUMERIC(24,6)`. Se comprueba antes de persistir que el valor sea Decimal finito y exactamente representable.
- Se reconsultan las filas persistidas para validar organización, actividad y unidad. El movimiento requiere la unidad base canónica exacta de la materia prima; la materia prima debe pertenecer a la organización del movimiento.
- `source_reference` tiene unicidad por organización. El comando `seed_i2_initial_stock` carga dos cantidades ficticias en `i1-demo` con identificadores de origen estables y se niega a sobrescribir una referencia existente con datos distintos.
- El saldo se deriva con `SUM(quantity)` de los movimientos firmados; no existe una segunda columna o tabla de saldo que pueda divergir del historial.
- La consulta/edición de recetas no crea movimientos ni altera el saldo. No hay pantallas ni endpoints HTTP de inventario en T14.

## Inmutabilidad y seguridad

Las escrituras por modelo rechazan guardar un movimiento ya persistido; el modelo rechaza `delete()` y el `QuerySet` bloquea `update`, `delete`, `bulk_update` y `bulk_create`. La migración instala triggers PostgreSQL contra `UPDATE`, `DELETE` y `TRUNCATE`. Para corregir una operación histórica se deberá insertar un movimiento compensatorio, no editar el registro original.

El trigger no impide a un propietario/administrador de la base deshabilitar o borrar triggers, alterar el esquema, eliminar o restaurar la base. La autorización de altas por usuario la comprueba `record_movement`: requiere una membresía activa de Responsable de barra para esa organización. El comando de carga inicial es una ruta de administración del entorno, está limitado al código `I1_DEMO_ORGANIZATION_CODE` y registra una etiqueta explícita de carga automatizada. No habilita escritura a Administración ni a Bartender; los permisos del circuito futuro de HU-I2-03 deberán concretarse en T15.

La pertenencia organizativa, el estado activo, la coincidencia de unidad base y la membresía son validaciones entre tablas de la aplicación; no son todas restricciones relacionales PostgreSQL. SQL directo de inserción podría omitir estas reglas y el servicio de autorización. Por tanto, las escrituras funcionales deben usar `record_movement` o el comando controlado. Las restricciones PostgreSQL sí impiden cantidad cero, signo incompatible, referencias duplicadas por organización y modificaciones/borrados/truncados históricos mientras permanezcan activos los triggers.

## Criterios de aceptación de T14

| Criterio | Resultado | Evidencia |
|---|---|---|
| Movimiento con materia prima, organización, cantidad/unidad, tipo/fecha, actor y referencia | Implementado | `apps/inventory/models.py`; migración `0001_initial` |
| Cantidad y unidad válidas, sin cero ni signo incorrecto | Implementado y probado | `test_invalid_zero_negative_entry_excess_scale_and_incompatible_unit_are_rejected`; restricciones `movement_quantity_nonzero`, `movement_in_positive`, `movement_out_negative` |
| Organización aislada y perfil de escritura limitado | Implementado en modelo/servicio y probado | `test_organization_mismatch_and_noncanonical_or_wrong_base_unit_are_rejected`; `test_actor_must_have_active_responsable_membership`; `test_authorized_service_writes_and_inactive_membership_is_denied` |
| La consulta de saldo revalida la organización persistida y no confía en un objeto de materia prima obsoleto | Implementado y probado | `test_balance_lookup_rechecks_persisted_organization_not_stale_material_instance` |
| Stock inicial persistido, recuperable exactamente e idempotente | Implementado y probado | `seed_i2_initial_stock`; `test_initial_movement_recovers_exact_decimal_and_derives_balance`; `test_initial_stock_command_is_idempotent_and_refuses_other_organization` |
| Saldo corresponde al historial persistido | Implementado como agregado derivado y probado | `stock_balance`; `test_signed_movements_reconcile_with_derived_balance` |
| Modificación y eliminación del historial bloqueadas | Implementado con validación ORM, manager y triggers PostgreSQL; probado en modelo, queryset y SQL | `test_movement_is_immutable_through_model_queryset_and_postgresql_trigger` |
| Lectura/edición de recetas no altera inventario | Cubierto por regresión | `test_recipe_read_and_edit_do_not_change_movement_or_balance` |
| Modelo ER, trazabilidad y SQL de comprobación documentados | Implementado | `docs/MODELO_DATOS_I1.md`, `docs/TRAZABILIDAD_Y_CALIDAD_I2.md`, consulta SQL siguiente |

## Verificación local ejecutada

Entorno real de esta sesión: Python 3.12.16, Django 5.2.19, Psycopg 3.3.9 y PostgreSQL 16.2 mediante `pgserver==0.1.4`, sobre conexión TCP local; no se usó SQLite. La carga inicial del entorno fue sobre una base temporal nueva y la suite de Django creó una base de pruebas separada. No se utilizó Docker Compose en esta sesión.

| Comprobación | Resultado observado |
|---|---|
| `python manage.py migrate --noinput` | Aplicó 24 migraciones en PostgreSQL 16.2, incluida `inventory.0001_initial` con triggers de inmutabilidad. |
| `python manage.py check` | Sin incidencias. |
| `python manage.py makemigrations --check --dry-run` | No detectó cambios de migración pendientes. |
| `python manage.py seed_i1_demo` y `seed_i1_catalog` | Prepararon organización, unidades, usuarios y catálogo ficticios requeridos. Las contraseñas temporales aparecieron en salida del comando y no se guardaron en el repositorio. |
| `python manage.py seed_i2_initial_stock` (dos invocaciones) | Primera ejecución creó dos movimientos iniciales ficticios (2000 ml y 500 ml); segunda reconoció ambas referencias existentes y no duplicó ni sobrescribió. |
| `python manage.py test --verbosity 1` | **83/83 pruebas superadas** en PostgreSQL 16.2, incluyendo 72 pruebas previas de I1/T11/T12/T13 y 11 pruebas nuevas de T14. |
| GitHub Actions / PostgreSQL 17.12 | **Correcto** en [run 46977520784](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46977520784), sobre el commit `5c91f8c`: PostgreSQL 17.12, migración limpia, `check` sin incidencias, sin cambios de migración y **83/83 pruebas superadas**. |

La primera ejecución de pruebas de esta tarea produjo un error únicamente en la prueba de referencia duplicada: el `full_clean()` del modelo detectó la colisión antes de llegar al `IntegrityError` esperado por el test. Se ajustó la prueba para comprobar el error de validación visible del modelo. Una repetición completa pasó 82/82; después se añadió una regresión para materia prima obsoleta en la consulta del saldo y la suite final superó 83/83. No se reportan otras incidencias.

## Consulta de verificación directa en PostgreSQL

La consulta lista los eventos iniciales ficticios y calcula el saldo por organización y materia prima a partir de todo el historial firmado:

```sql
SELECT
    o.code AS organization_code,
    rm.code AS raw_material_code,
    m.unit_id AS base_unit,
    m.movement_type,
    m.source_reference,
    m.quantity AS movement_quantity,
    SUM(m.quantity) OVER (
        PARTITION BY m.organization_id, m.raw_material_id
        ORDER BY m.occurred_at, m.id
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS running_balance,
    SUM(m.quantity) OVER (
        PARTITION BY m.organization_id, m.raw_material_id
    ) AS current_balance
FROM inventory_inventorymovement AS m
JOIN access_organization AS o ON o.id = m.organization_id
JOIN catalog_rawmaterial AS rm ON rm.id = m.raw_material_id
WHERE m.organization_id = (SELECT id FROM access_organization WHERE code = 'i1-demo')
ORDER BY rm.code, m.occurred_at, m.id;
```

Para verificar la columna física `NUMERIC(24,6)`:

```sql
SELECT data_type, numeric_precision, numeric_scale
FROM information_schema.columns
WHERE table_name = 'inventory_inventorymovement' AND column_name = 'quantity';
```

La prueba automatizada observó el resultado `numeric`, precisión 24 y escala 6.

## Comandos reproducibles

En el entorno descrito, con las variables de PostgreSQL del proyecto configuradas:

```sh
python manage.py migrate --noinput
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py seed_i1_demo
python manage.py seed_i1_catalog
python manage.py seed_i2_initial_stock
python manage.py seed_i2_initial_stock
python manage.py test --verbosity 1
```

## Pendiente antes de aceptar T14

- Revisión técnica independiente y aceptación funcional del estudiante.
- Acordar con el tutor la matriz de permisos futura para movimientos/preparaciones; el Responsable es el único perfil de escritura admitido por el servicio T14 actual y el comando inicial solo se ejecuta en el entorno de gestión.
- T15, T16 y T17 no se implementan aquí. No se afirma que PB-010/PB-026 integral ni HU-I2-03 estén completos.

La issue #14 permanece abierta; no se registran horas reales. La línea base, propuesta operativa, estimaciones e ítems originales del Product Backlog no se han modificado.
