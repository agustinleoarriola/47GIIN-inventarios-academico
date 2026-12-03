# Resultados de T14 — movimientos de inventario y stock inicial (PB-010/PB-026)

**Fecha de ejecución:** 02/12/2026.  
**Issue:** [#14 — T14, movimientos y stock inicial](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/14).  
**Historia:** HU-I2-03. **Rama:** `feat/t14-inventory-movements`, creada desde `main` integrado.  
**Estado:** T14 aceptada por el estudiante el 03/12/2026; PR #21 integrada; issue #14 cerrada; HU-I2-03 permanece In Progress porque continúa T15.  
**Estimación de planificación:** 2 h; es una previsión académica, no un registro de horas trabajadas.  
**Datos:** solo datos ficticios.

## Alcance implementado

- `InventoryMovement` relaciona organización, materia prima, cantidad firmada, unidad base, tipo, fecha, actor/etiqueta de actor y referencia de origen.
- Las entradas (`initial`, `in`) exigen cantidad positiva; las salidas (`out`) usan signo negativo; los ajustes admiten ambos signos. Cero no se permite.
- La cantidad usa `ExactDecimalField(24, 6)` y PostgreSQL `NUMERIC(24,6)`. Se comprueba antes de persistir que el valor sea Decimal finito y exactamente representable.
- Se reconsultan las filas persistidas para validar organización, actividad y unidad. El movimiento requiere la unidad base canónica exacta de la materia prima; la materia prima debe pertenecer a la organización del movimiento.
- `source_reference` tiene unicidad por organización. El comando `seed_i2_initial_stock` carga dos cantidades ficticias en `i1-demo` con identificadores de origen estables y se niega a sobrescribir una referencia existente con datos distintos.
- El saldo se deriva con `SUM(quantity)` de los movimientos firmados; no existe una segunda columna o tabla de saldo que pueda divergir del historial.
- La unidad base persistida de una materia prima no puede cambiar mediante `RawMaterial.save()`. `stock_balance` comprueba además cada unidad histórica y falla de forma explícita si encuentra un registro incompatible; nunca suma, por ejemplo, ml y g.
- La consulta/edición de recetas no crea movimientos ni altera el saldo. No hay pantallas ni endpoints HTTP de inventario en T14.

## Inmutabilidad y seguridad

Las escrituras por modelo rechazan guardar un movimiento ya persistido; el modelo rechaza `delete()` y el `QuerySet` bloquea `update`, `delete`, `bulk_update` y `bulk_create`. La migración instala triggers PostgreSQL contra `UPDATE`, `DELETE` y `TRUNCATE`. Para corregir una operación histórica se deberá insertar un movimiento compensatorio, no editar el registro original. La unidad base de `RawMaterial` queda protegida en `save()`, de forma coherente con T11.

El trigger no impide a un propietario/administrador de la base deshabilitar o borrar triggers, alterar el esquema, eliminar o restaurar la base. La autorización de altas por usuario la comprueba `record_movement`: requiere una membresía activa de Responsable de barra para esa organización. El comando de carga inicial es una ruta de administración del entorno, está limitado al código `I1_DEMO_ORGANIZATION_CODE` y registra una etiqueta explícita de carga automatizada. No habilita escritura a Administración ni a Bartender; los permisos del circuito futuro de HU-I2-03 deberán concretarse en T15.

La pertenencia organizativa, el estado activo, la coincidencia de unidad base y la membresía son validaciones entre tablas de la aplicación; no son todas restricciones relacionales PostgreSQL. `QuerySet.update()` en `RawMaterial` omite el guardado normal y puede cambiar la unidad base; SQL directo también puede hacerlo o insertar movimientos con unidad no coincidente. La consulta de saldo detecta filas históricas incompatibles y rechaza el cálculo, pero no revierte ni repara datos escritos por rutas no validadas. SQL directo de inserción de movimientos podría omitir las reglas del modelo y el servicio de autorización. Por tanto, las escrituras funcionales deben usar `record_movement` o el comando controlado. Las restricciones PostgreSQL actuales impiden cantidad cero, signo incompatible, referencias duplicadas por organización y modificaciones/borrados/truncados históricos mientras permanezcan activos los triggers; no sustituyen las validaciones dimensionales y de tenant entre tablas.

La prueba `InventoryMovementTransactionTests` hereda de `TransactionTestCase` y comprueba con los triggers activos que varias líneas se pueden insertar en una transacción y que un rollback revierte el conjunto. Django vacía una base transaccional con `TRUNCATE`, que el trigger de producción debe rechazar. Para que las pruebas no alteren esa garantía, el helper deshabilita ambos triggers únicamente durante el teardown de una base `test_*` y los restaura incluso si el flush falla; se niega a operar si la base no tiene dicho prefijo. El código de migración/producción no cambia y las aserciones de inmutabilidad siguen probándose con los triggers activos. T15/T16 deben usar escrituras validadas individuales dentro de `transaction.atomic()`; no se debe usar `bulk_create` ni desactivar triggers para las operaciones del producto. La concurrencia debe bloquear las materias primas afectadas y usar una referencia única por evento; T14 verifica transacción multi-línea, pero aún no implementa ni acredita la serialización de consumos concurrentes.

## Criterios de aceptación de T14

| Criterio | Resultado | Evidencia |
|---|---|---|
| Movimiento con materia prima, organización, cantidad/unidad, tipo/fecha, actor y referencia | Implementado | `apps/inventory/models.py`; migración `0001_initial` |
| Cantidad y unidad válidas, sin cero ni signo incorrecto | Implementado y probado | `test_invalid_zero_negative_entry_excess_scale_and_incompatible_unit_are_rejected`; restricciones `movement_quantity_nonzero`, `movement_in_positive`, `movement_out_negative` |
| Organización aislada y perfil de escritura limitado | Implementado en modelo/servicio y probado | `test_organization_mismatch_and_noncanonical_or_wrong_base_unit_are_rejected`; `test_actor_must_have_active_responsable_membership`; `test_authorized_service_writes_and_inactive_membership_is_denied` |
| La consulta de saldo revalida la organización persistida y no confía en un objeto de materia prima obsoleto | Implementado y probado | `test_balance_lookup_rechecks_persisted_organization_not_stale_material_instance` |
| Stock inicial persistido, recuperable exactamente e idempotente | Implementado y probado | `seed_i2_initial_stock`; `test_initial_movement_recovers_exact_decimal_and_derives_balance`; `test_initial_stock_command_is_idempotent_and_refuses_other_organization` |
| Saldo corresponde al historial persistido | Implementado como agregado derivado y probado | `stock_balance`; `test_signed_movements_reconcile_with_derived_balance` |
| La unidad base no cambia mediante `RawMaterial.save()`; saldo heredado con otra unidad no mezcla magnitudes | Implementado y probado | `test_base_unit_cannot_change_after_inventory_exists_and_original_balance_is_preserved`; `test_balance_refuses_legacy_movement_with_incompatible_unit_without_combining_values` |
| Modificación y eliminación del historial bloqueadas | Implementado con validación ORM, manager y triggers PostgreSQL; probado en modelo, queryset y SQL | `test_movement_is_immutable_through_model_queryset_and_postgresql_trigger` |
| Los triggers permiten insertar varias líneas en una transacción y revertirlas atómicamente | Implementado y probado sin desactivar triggers | `test_immutable_triggers_allow_atomic_multi_movement_insert_and_rollback` |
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
| `python manage.py test --verbosity 1` | **88/88 pruebas superadas** en PostgreSQL 16.2, incluyendo 72 pruebas previas de I1/T11/T12/T13 y 16 pruebas de T14. |
| GitHub Actions / PostgreSQL 17.12 | Tras la corrección, correcto en [run 47003189272](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/47003189272), commit `c0aacdd`: PostgreSQL 17.12, migraciones y `check` correctos, sin cambios de migración y **88/88 pruebas superadas**. El run anterior `46977520784` (83/83 sobre `5c91f8c`) valida únicamente el estado previo al defecto dimensional. |

La primera ejecución de pruebas de esta tarea produjo un error únicamente en la prueba de referencia duplicada: el `full_clean()` del modelo detectó la colisión antes de llegar al `IntegrityError` esperado por el test. Se ajustó la prueba para comprobar el error de validación visible del modelo. Una repetición completa pasó 82/82; después se añadió una regresión para materia prima obsoleta en la consulta del saldo y la suite final superó 83/83. No se reportan otras incidencias.

## Revisión independiente y corrección dimensional — 03/12/2026

El tutor principal revisó independientemente el commit `a3812c3`: confirmó 83/83 pruebas en PostgreSQL 16.2, 24 migraciones, `check` limpio, sin cambios de migración y Actions satisfactorio. Esa revisión reprodujo que el guardado normal permitía cambiar una materia prima de ml a g después de registrar 2000 ml, tras lo que el saldo añadía una entrada de 10 g y devolvía 2010. Este resultado pertenece a la ejecución independiente del tutor, no a la ejecución local de esta sesión.

La corrección en `feat/t14-inventory-movements` bloquea cambios de `base_unit_id` en `RawMaterial.save()` y hace que `stock_balance` compruebe que cada movimiento persistido conserve la unidad base actual antes de agregar. Se añadieron pruebas del intento de cambio, conservación del saldo original, detección de una fila heredada inválida insertada por SQL y del comportamiento transaccional de varias líneas y escrituras concurrentes con `TransactionTestCase`. La ejecución local posterior aplicó 24 migraciones en PostgreSQL 16.2, pasó `check`, no encontró cambios de migración y superó 88/88 pruebas. Actions repitió satisfactoriamente estas comprobaciones sobre PostgreSQL 17.12.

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

## Revisión independiente, aceptación e integración — 03/12/2026

El tutor principal revisó independientemente el commit `e567c66` sobre PostgreSQL 16.2. Informó 88/88 pruebas superadas, 24 migraciones aplicadas, `check` sin incidencias y ausencia de cambios de migración. También confirmó Actions satisfactorio sobre PostgreSQL 17.12 y reprodujo el defecto dimensional original: el modelo bloquea el cambio de unidad base y el servicio de saldo detecta inconsistencias introducidas por escrituras ORM masivas, sin mezclar magnitudes; los datos originales permanecen y los triggers siguen activos. Estos resultados son del tutor y no se atribuyen a la sesión de implementación.

Tras la aceptación expresa del estudiante, la PR #21 se integró en `main` el 03/12/2026 con merge commit [`0e7690f`](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/0e7690fc5f4c5897102bfffb7416afd1005b97cb). La verificación posintegración de esta sesión volvió a aplicar 24 migraciones en una base PostgreSQL 16.2 nueva, ejecutó `check`, `makemigrations --check --dry-run` y la suite completa: 88/88 pruebas superadas. GitHub Actions verificó el merge commit en PostgreSQL 17.12: [run 47004682621](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/47004682621), satisfactorio, con 88/88 pruebas y checks limpios.

Quedan verificados los criterios de aceptación descritos arriba dentro del alcance T14. La issue #14 se cierra tras la aceptación; T14 pasa a Done. HU-I2-03 sigue In Progress porque T15 aún desarrolla el registro de preparaciones y T16/T17 permanecen pendientes. No se registran horas efectivas. La planificación, estimaciones e ítems del Product Backlog permanecen sin cambios.
