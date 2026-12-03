# Resultados de T15 — preparaciones y consumos transaccionales

**Fecha de trabajo/verificación:** 03/12/2026 (Europe/Madrid).  
**Issue:** [#16 — T15, PB-029/PB-030](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/16).  
**Rama:** `feat/t15-preparations-consumption`, creada desde `main` actualizado tras la integración de T14.  
**Estado:** In Progress; pendiente de revisión técnica y aceptación; issue abierta.  
**PR:** [#22 — T15: registro transaccional de preparaciones y consumos](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/pull/22), abierta y sin integrar.  
**Estimación de planificación:** 4 h, previsión académica sin equivalencia a tiempo real trabajado.  
**Datos:** exclusivamente ficticios.

## Implementación

- `Preparation` registra UUID, organización, receta, cantidad entera producida, fecha/hora de creación y usuario actor.
- `PreparationConsumption` conserva una instantánea de cada ingrediente aplicado: referencia a línea de receta, materia prima, cantidad/unidad definidas en la receta, cantidad consumida en unidad base y vínculo uno a uno a su movimiento. La retirada de un ingrediente es lógica, de modo que la FK protegida y el snapshot histórico se conservan; las preparaciones nuevas solo consideran componentes activos.
- Toda fila de snapshot requiere una FK no nula y única al movimiento; no queda persistible un consumo sin evento de inventario asociado.
- El movimiento negativo de cada componente lleva referencia única `prep:<preparation-uuid>:line:<snapshot-uuid>:ingredient:<ingredient-id>`. La preparación agrupa sus consumos; cada evento se identifica individualmente con la unicidad por organización de T14.
- `register_preparation` usa `transaction.atomic()`, exige membresía activa Bartender en la organización, receta activa del tenant, ingredientes y materias primas activas y conversiones exactas con `convert_quantity`. Rechaza cantidad no entera/no positiva, receta vacía, inactiva o de otra organización, componente inactivo/externo y cantidades no representables antes de guardar.
- La ruta `/preparaciones/alta/` permite al Bartender registrar; `/preparaciones/<uuid>/` muestra actor, receta, cantidad producida y movimientos asociados. Las dos rutas vuelven a verificar la membresía y limitan consultas a su organización. El enlace se muestra en la pantalla protegida solo al perfil Bartender.
- `record_movement` permanece limitado a Responsable. La vía dedicada `record_preparation_consumption` permite solo movimientos de tipo Consumo con referencia de preparación; no se añadió permiso general de movimientos para Bartender. No se amplió la escritura a Administración.
- El escritor dedicado recibe una preparación y un componente persistidos, y vuelve a leer sus datos para comprobar organización, actor, perfil activo, asociación receta/componente, materia prima, unidad y cantidad. Genera movimiento y snapshot dentro de una transacción atómica. No acepta una referencia externa; un contexto de escritura limitado al servicio impide el uso ordinario directo del modelo para crear consumos.
- La creación de una preparación y de sus snapshots requiere un contexto de registro interno a `register_preparation()`. El escritor de consumos comprueba que la preparación indicada coincide con ese registro activo y rechaza invocaciones posteriores, incluso si se añade después un ingrediente válido a la receta. El `save()` del modelo y `bulk_create()` de preparaciones también rechazan la creación ordinaria fuera del servicio.
- Las preparaciones y los snapshots son inmutables: `save()`/`delete()` del modelo bloquean mutaciones ordinarias y triggers PostgreSQL bloquean `UPDATE`, `DELETE` y `TRUNCATE`, también cuando se utilizan operaciones masivas ORM o SQL directo. Los triggers no validan por sí solos relaciones entre tablas en `INSERT`; SQL directo de inserción y un administrador capaz de desactivar triggers pueden eludir las validaciones de aplicación. La integridad entre preparación, actor, línea, unidad, cantidad y movimiento se garantiza por el camino validado de servicio.
- La instantánea guarda cantidades aplicadas al momento de preparar. Cambiar después la cantidad de la receta no modifica el snapshot ni el movimiento histórico. Las FK `PROTECT` conservan referencias.

## Criterios y estado

| Criterio T15 | Estado | Evidencia automatizada o límite |
|---|---|---|
| Preparar una unidad y varias unidades | Cubierto | `test_one_preparation_creates_exact_linked_consumption_movements`; `test_multiple_preparations_scale_each_decimal_consumption` |
| Exactitud Decimal, varias materias primas y conversión L → ml | Cubierto | Pruebas anteriores; ingrediente de volumen usa 0,7 L → 700 ml y otra materia prima usa ml; saldo PostgreSQL se recupera como Decimal. |
| Preparación/actor/receta y cada movimiento asociados sin ambigüedad | Cubierto | FK one-to-one y source ref por línea; se verifican tenant, actor, materia prima y cantidad. |
| No se guarda un snapshot sin su movimiento asociado | Cubierto | `test_consumption_snapshot_requires_linked_movement`; FK obligatoria y única. |
| Bartender no puede usar el escritor general de movimientos | Cubierto | `test_bartender_cannot_use_general_movement_writer`; el servicio general conserva autorización exclusiva de Responsable. |
| Atomicidad, rollback total ante fallo intermedio | Cubierto | `test_failure_after_first_movement_rolls_back_everything`; excepción inyectada tras primer consumo, sin preparación, snapshot ni movimiento residual. |
| Cantidad inválida; receta/material inactivo | Cubierto | `test_invalid_quantity_inactive_recipe_and_material_are_rejected`; no crea movimiento para material inactivo. |
| Bartender autorizado; otros perfiles y otra organización denegados | Cubierto | `test_other_organization_and_non_bartender_cannot_register`; `test_inactive_membership_and_organization_deny`; `test_http_rejects_responsable_and_foreign_records`. |
| Resultado consultable; aislamiento organizativo | Cubierto | `test_http_form_authorized_for_bartender_and_read_result`; detail GET de entidad extranjera devuelve 404. |
| Cambios posteriores de receta no reescriben consumos históricos | Cubierto | `test_recipe_change_does_not_rewrite_historical_snapshot_or_movement`. |
| Lectura de recetas no modifica el inventario | Cubierto como regresión | `test_read_only_recipe_does_not_change_movements_or_balances`, junto con la regresión previa de T14. |
| Retirar un ingrediente consumido sin error, conservar snapshot/movimiento y excluirlo de preparaciones posteriores | Cubierto tras corrección | `test_used_ingredient_can_be_retired_without_losing_history_and_is_not_reused`; `RecipeIngredient.is_active` y restricción única condicional para componentes activos. |
| Rechazar preparación inexistente y movimiento de consumo huérfano | Cubierto tras corrección | `test_consumption_service_rejects_fake_preparation_and_direct_orphan_movement`; una referencia no autoriza por sí sola el movimiento. |
| Una misma preparación no puede registrar dos veces el mismo ingrediente | Cubierto tras corrección | `test_one_preparation_cannot_consume_the_same_recipe_line_twice`; unicidad PostgreSQL `(preparation, ingredient)` con rollback del movimiento. |
| Una preparación histórica no admite consumos nuevos tras cambiar la receta | Cubierto tras corrección | `test_recipe_change_cannot_add_consumption_to_a_historical_preparation`; los recuentos de snapshots/movimientos y el saldo de la nueva materia prima permanecen iguales. |
| No se pueden crear preparaciones incompletas mediante ORM normal ni `bulk_create` | Cubierto tras corrección | `test_incomplete_preparation_cannot_be_created_outside_registration_service`; el único camino admitido es el registro atómico. |
| Impedir edición/borrado de preparaciones y mutación de snapshots históricos | Cubierto tras corrección | `test_persisted_preparation_and_snapshot_are_immutable_in_model_and_postgresql`; protección de modelo y triggers. |
| Rechazar solicitudes duplicadas | Pendiente T16 | No se implementa una clave idempotente para reenvío del mismo formulario. |
| Rechazar stock insuficiente sin descuento parcial | Pendiente T16 | T15 aún no consulta/excluye saldos insuficientes. |
| Serializar consumos concurrentes | Pendiente T16 | T15 aún no implementa estrategia de bloqueo del saldo. |
| Actions sobre PostgreSQL 17.12 para la última corrección | Cubierto | [Run 47013502514](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/47013502514), commit `55ea3e3`: 106/106, 30 migraciones, `check` y migraciones pendientes correctas. |

T15 no afirma completos los criterios PB-031/PB-032 de T16. El control de insuficiencia y concurrencia debe agregarse antes de considerar seguro el uso operativo concurrente.

## Verificación realmente ejecutada

Entorno: Python 3.12.16, Django 5.2.19, Psycopg 3.3.9 y PostgreSQL 16.2 local mediante pgserver. Se creó una base vacía y las pruebas usaron datos ficticios. La instancia se inició escuchando en TCP local por la política del contenedor; no se usó SQLite ni Docker Compose en esta sesión.

| Comprobación | Resultado observado |
|---|---|
| `python manage.py migrate --noinput` | Aplicó 30 migraciones desde una base nueva, incluidas `recipes.0002` (retirada lógica de componentes), `preparations.0003` (triggers históricos) y `preparations.0004` (un ingrediente por preparación). |
| `python manage.py check` | Sin incidencias. |
| `python manage.py makemigrations --check --dry-run` | No detectó cambios pendientes. |
| `python manage.py test --verbosity 1` | **106/106 pruebas superadas**: 88 de regresión I1/T11–T14 y 18 de T15. |
| GitHub Actions / PostgreSQL 17.12 | **106/106 pruebas superadas** en [run 47013502514](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/47013502514), commit `55ea3e3`; 30 migraciones, Django check limpio y sin cambios de migración pendientes. |
| Pruebas manuales con navegador | No realizadas; el cliente HTTP de Django cubre formularios, permisos y detalle. |

Durante las primeras pasadas, una aserción esperaba `700.000000` en HTML. La plantilla presenta el decimal localizado `700,000000`; se ajustó el test a la salida española. También se reforzó la FK al movimiento para no aceptar snapshots huérfanos y se añadieron pruebas que impiden al Bartender usar el servicio de movimientos general.

## Revisión independiente posterior y correcciones (03/12/2026)

El tutor principal revisó independientemente el commit `7214955`. Informó 100/100 pruebas superadas sobre PostgreSQL 16.2, 27 migraciones, `manage.py check` sin incidencias, sin migraciones pendientes y GitHub Actions satisfactorio. Esa revisión detectó: (1) HTTP 500 al retirar un ingrediente utilizado, (2) posibilidad de generar un movimiento usando una referencia ficticia sin preparación real y (3) posibilidad de cambiar una preparación ya registrada sin ajustar consumos históricos. Esos resultados corresponden a su ejecución y al commit indicado, no a la ejecución local de esta corrección.

En la corrección inicial se retiró lógicamente el ingrediente y se conservaron el FK y el snapshot; el servicio dedicado validaba los registros persistidos y las preparaciones/snapshots quedaron protegidos mediante modelo y triggers. En la segunda revisión técnica independiente, el tutor probó el commit `9a73b87`: confirmó 104/104 pruebas, 30 migraciones, checks limpios y Actions satisfactorio, y reprodujo que tras editar una receta podía agregarse un ingrediente nuevo a una preparación histórica, descontando existencias. Este hallazgo se atribuye a esa revisión y no a la ejecución local.

Para resolver el defecto, la única vía de aplicación para crear una preparación, sus snapshots y movimientos es el bloque atómico de `register_preparation()`. El servicio de consumo comprueba el contexto activo y UUID de la preparación que se está registrando y rechaza cualquier llamada posterior, incluso si la receta fue modificada. Los modelos rechazan creación directa ordinaria y `bulk_create()` de preparaciones, evitando registros incompletos por las vías ORM normales. La suite local pasó 106/106 en PostgreSQL 16.2 limpio; `migrate` aplicó 30 migraciones, `check` no detectó incidencias y `makemigrations --check --dry-run` no encontró cambios pendientes. La ejecución independiente de CI sobre PostgreSQL 17.12 también pasó 106/106 en el commit `55ea3e3` ([run 47013502514](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/47013502514)).

## Controles ampliados en T16

En T15, la repetición de solicitudes, la insuficiencia de stock y la serialización concurrente todavía estaban pendientes. T16 aborda estos puntos con una clave idempotente persistida, locks ordenados de materias primas y verificación de existencias dentro de la misma transacción; su implementación y pruebas se registran en [RESULTADOS_T16.md](RESULTADOS_T16.md). El proceso mantiene activos los triggers de inmutabilidad de T14/T15.

## Comandos reproducibles

Con PostgreSQL disponible y variables de conexión del repositorio:

```sh
python manage.py migrate --noinput
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test --verbosity 2
```

La receta y materias primas de la suite son datos ficticios creados por tests; no se inventan horas efectivas ni ejecuciones manuales.

## Aceptación y seguimiento

El tutor aceptó T15 tras la revisión independiente del commit `4acc75b`, que confirmó 106/106 pruebas en PostgreSQL 16.2, 30 migraciones, `check` limpio y ausencia de cambios pendientes. PR #22 se integró en `main` como merge commit `cc7397dda1d3a7e539cd990771348bed1f2c22fd`; la issue #16 se cerró y T15 quedó en Done. La suite posintegración fue 106/106 en PostgreSQL 17.12 y las comprobaciones quedaron limpias en [Actions run 47017953066](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/47017953066). HU-I2-03 permanece In Progress por T16/T17. No se alteró el Product Backlog, la estimación de 4 h ni la planificación, y no se anotan horas efectivas.
