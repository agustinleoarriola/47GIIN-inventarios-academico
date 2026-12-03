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
- `PreparationConsumption` conserva una instantánea de cada ingrediente aplicado: referencia a línea de receta, materia prima, cantidad/unidad definidas en la receta, cantidad consumida en unidad base y vínculo uno a uno a su movimiento.
- Toda fila de snapshot requiere una FK no nula y única al movimiento; no queda persistible un consumo sin evento de inventario asociado.
- El movimiento negativo de cada componente lleva referencia única `prep:<preparation-uuid>:line:<consumption-uuid>`. La preparación agrupa sus consumos; cada evento se identifica individualmente con la unicidad por organización de T14.
- `register_preparation` usa `transaction.atomic()`, exige membresía activa Bartender en la organización, receta activa del tenant, ingredientes y materias primas activas y conversiones exactas con `convert_quantity`. Rechaza cantidad no entera/no positiva, receta vacía, inactiva o de otra organización, componente inactivo/externo y cantidades no representables antes de guardar.
- La ruta `/preparaciones/alta/` permite al Bartender registrar; `/preparaciones/<uuid>/` muestra actor, receta, cantidad producida y movimientos asociados. Las dos rutas vuelven a verificar la membresía y limitan consultas a su organización. El enlace se muestra en la pantalla protegida solo al perfil Bartender.
- `record_movement` permanece limitado a Responsable. La vía dedicada `record_preparation_consumption` permite solo movimientos de tipo Consumo con referencia de preparación; no se añadió permiso general de movimientos para Bartender. No se amplió la escritura a Administración.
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
| Rechazar solicitudes duplicadas | Pendiente T16 | No se implementa una clave idempotente para reenvío del mismo formulario. |
| Rechazar stock insuficiente sin descuento parcial | Pendiente T16 | T15 aún no consulta/excluye saldos insuficientes. |
| Serializar consumos concurrentes | Pendiente T16 | T15 aún no implementa estrategia de bloqueo del saldo. |
| Actions sobre PostgreSQL 17.12 | Cubierto para el commit de código | Run [47006956323](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/47006956323), commit `80e65a5`: 100 pruebas, migraciones y comprobaciones correctas. Un commit documental posterior no altera el código verificado. |

T15 no afirma completos los criterios PB-031/PB-032 de T16. El control de insuficiencia y concurrencia debe agregarse antes de considerar seguro el uso operativo concurrente.

## Verificación realmente ejecutada

Entorno: Python 3.12.16, Django 5.2.19, Psycopg 3.3.9 y PostgreSQL 16.2 local mediante pgserver. Se creó una base vacía y las pruebas usaron datos ficticios. La instancia se inició escuchando en TCP local por la política del contenedor; no se usó SQLite ni Docker Compose en esta sesión.

| Comprobación | Resultado observado |
|---|---|
| `python manage.py migrate --noinput` | Aplicó 27 migraciones desde una base nueva, incluidas `inventory.0002` y `preparations.0001/0002`. |
| `python manage.py check` | Sin incidencias. |
| `python manage.py makemigrations --check --dry-run` | No detectó cambios pendientes. |
| `python manage.py test --verbosity 2` | **100/100 pruebas superadas**: 88 de regresión I1/T11–T14 y 12 de T15. |
| GitHub Actions / PostgreSQL 17.12 | **100/100 pruebas superadas** en [run 47006956323](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/47006956323), commit `80e65a5`; migraciones, `check`, `makemigrations --check` y respuesta HTTP 200 al login correctos. |
| Pruebas manuales con navegador | No realizadas; el cliente HTTP de Django cubre formularios, permisos y detalle. |

Durante las primeras pasadas, una aserción esperaba `700.000000` en HTML. La plantilla presenta el decimal localizado `700,000000`; se ajustó el test a la salida española. También se reforzó la FK al movimiento para no aceptar snapshots huérfanos y se añadieron pruebas que impiden al Bartender usar el servicio de movimientos general. La versión final superó las verificaciones locales y Actions indicadas arriba.

## Límites de diseño por preparar para T16

La operación es atómica y los eventos tienen referencias únicas individuales, pero dos POST distintos pueden aún crear dos preparaciones iguales si el usuario duplica el envío. El saldo puede descender por debajo de cero si no hay existencia suficiente. No hay bloqueo concurrente de materias primas durante la validación del saldo. Para T16, antes de descontar se deberá bloquear todas las materias primas de la receta en orden estable, volver a calcular el saldo dentro de la transacción, rechazar la operación completa ante cualquier insuficiencia y establecer un mecanismo de idempotencia de petición sin colisionar movimientos legítimos. No se relajan los triggers de inmutabilidad.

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

Issue #16 permanece abierta. HU-I2-03 se mantiene In Progress. No se alteró el Product Backlog, la estimación de 4 h ni la planificación. La implementación espera revisión técnica independiente y aceptación funcional. T16 y T17 no se han iniciado.
