# Resultados de T16 — idempotencia y consistencia del inventario

**Fecha de ejecución local:** 03/12/2026.  
**Rama:** `feat/t16-inventory-consistency`, creada desde `main` tras integrar T15.  
**Commit base:** merge de T15 `cc7397dda1d3a7e539cd990771348bed1f2c22fd`.  
**Commit de código verificado:** `6545a15d6962fb25e35dd301a90b751fec49fc81`.  
**PR:** [#23 — T16: controlar duplicados y existencias concurrentes](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/pull/23), integrada en `main`.  
**Merge commit:** `1bb710f3f499fa38e28af77d3f273fd99858cce8`.  
**Issue:** [#17 — PB-031/PB-032](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/17), cerrada tras la aceptación del estudiante.  
**Estado:** Done. HU-I2-03 permanece In Progress. T17 se inicia en una rama independiente.

## Alcance implementado

- `PreparationRequest` guarda una clave idempotente única por organización, huella SHA-256 de organización, actor, receta y cantidad, y vínculo con la preparación creada. El registro y la preparación se confirman juntos dentro de `transaction.atomic()`.
- Repetir la misma clave con los mismos datos devuelve la preparación previamente creada sin volver a descontar. Reutilizar la clave con actor, receta o cantidad distintos devuelve un error de validación sin mutar el historial.
- La interfaz envía una clave UUID oculta para cada formulario nuevo. La misma clave se conserva al reintentar un envío; no se publican credenciales ni secretos.
- Antes de calcular saldos, el servicio bloquea en orden determinista la receta, sus líneas ordenadas y todas las materias primas afectadas ordenadas por clave primaria (`SELECT ... FOR UPDATE`).
- El saldo se consulta después de adquirir los bloqueos y dentro de la misma transacción que registra preparación, movimientos y snapshots. Se agrupan las necesidades por materia prima; la insuficiencia de cualquiera rechaza el conjunto antes de escribir consumos.
- Se conserva la aritmética Decimal/NUMERIC, la autorización Bartender, el aislamiento por organización y el historial inmutable de movimientos.

## Pruebas añadidas

| Caso | Prueba / verificación |
|---|---|
| Repetición procesada | Misma clave y datos devuelve el mismo UUID de preparación; movimientos, snapshots y saldo no cambian. |
| Reintento simultáneo con la misma clave | Dos hilos/conexiones PostgreSQL independientes reciben el mismo resultado; una preparación y un único consumo. |
| Clave reutilizada con datos distintos | Error de validación; no crea preparación ni altera consumo/saldo. |
| Stock insuficiente de un ingrediente | Rechazo explícito antes de crear preparación, consumo o movimiento. |
| Uno de varios ingredientes insuficiente | Rollback/conjunto sin descuentos parciales; saldos permanecen intactos. |
| Stock exactamente disponible | El consumo exacto se acepta; tres consumos decimales sucesivos de 0,1 ml vacían 0,3 ml sin residuo. |
| PT-I2-11, carrera por las últimas existencias | Dos claves distintas intentan consumir 50 ml con saldo de 50 ml mediante conexiones PostgreSQL independientes; exactamente una gana, la otra recibe insuficiencia y el saldo queda en 0 ml. |
| Regresión anterior | La suite incluye las 106 pruebas previas de I1 y T11–T15. |

## Ejecución local observada

| Comprobación | Resultado |
|---|---|
| Base de datos | PostgreSQL real 16.2, base limpia `inventarios_t16`; el servidor se inició solo durante la ejecución local. |
| `python manage.py migrate --noinput` | Aplicó 31 migraciones, incluida `preparations.0005_preparation_request_idempotency`. |
| `python manage.py check` | Sin incidencias. |
| `python manage.py makemigrations --check --dry-run` | No detectó cambios pendientes. |
| `python manage.py test --verbosity 1` | 113/113 pruebas superadas; incluye las 106 de regresión y los casos nuevos, con PT-I2-11 sobre conexiones PostgreSQL independientes. |
| Verificación independiente de T15 en `main` | Tras integrar PR #22, Actions run [47017953066](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/47017953066) pasó 106/106 en PostgreSQL 17.12. |
| GitHub Actions / T16 | **113/113 pruebas superadas** en PostgreSQL 17.12, base de CI limpia; 31 migraciones, Django check sin incidencias y sin cambios de migración. [Run 47019705270](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/47019705270), commit `6545a15`. |

## Revisión independiente y aceptación

El tutor principal revisó independientemente el commit `580ad16` sobre PostgreSQL 16.2 y confirmó 113/113 pruebas, 31 migraciones, `manage.py check` sin incidencias y ausencia de cambios de migración pendientes. También confirmó Actions satisfactorio con PostgreSQL 17.12.

La prueba independiente adicional usó dos recetas distintas con una materia prima compartida y 500 ml iniciales. Dos conexiones PostgreSQL independientes intentaron consumir 500 ml simultáneamente: una operación se confirmó y la otra se rechazó por existencias insuficientes. El saldo terminó en 0 ml, con una preparación, un snapshot y una solicitud persistida. Esta ejecución pertenece al tutor, no a la ejecución local de T16.

El estudiante aceptó T16. Se integró la PR #23 en `main` como `1bb710f3f499fa38e28af77d3f273fd99858cce8`; la issue #17 se cerró y T16 se marcó Done. La verificación posmerge de Actions [run 47022291202](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/47022291202) pasó sobre PostgreSQL 17.12: 113/113 pruebas, 31 migraciones, configuración y migraciones limpias, y comprobación HTTP 200 del servidor. Se repitió localmente en la versión integrada sobre una base PostgreSQL 16.2 nueva: 31 migraciones, `pip check`, `manage.py check`, `makemigrations --check --dry-run` y 113/113 pruebas. La ejecución local del contenedor Docker Compose no está disponible en este entorno; la ejecución posmerge de Actions sí usó la configuración Compose con PostgreSQL 17.12.

En una primera pasada de T16, las pruebas transaccionales encontraron que el vaciado de Django podía retirar las unidades sembradas por migración; se corrigió el fixture del `TransactionTestCase` para recuperar/crear explícitamente `ml`. La repetición completa terminó satisfactoriamente. No se usó SQLite ni se simularon los bloqueos.

## Límites

La idempotencia cubre las solicitudes procesadas que llegan con la misma clave y payload. La clave es única por organización y su huella incluye el actor; el acceso continúa sujeto a autorización activa. La creación del registro y de la preparación comparte transacción: una operación rechazada por stock insuficiente no deja una clave consumida.

Los bloqueos de fila dependen de PostgreSQL y del aislamiento usual READ COMMITTED; SQLite no acredita PT-I2-11. Las operaciones ORM masivas, SQL directo y administradores capaces de modificar esquema o triggers pueden omitir reglas de aplicación. Las garantías de este incremento se prueban a través de los servicios/rutas normales y restricciones de base explícitas, no frente a un administrador de base de datos hostil. La estrategia de ordenación reduce interbloqueos entre materias primas, pero no sustituye la gestión/registro operativo de interbloqueos en todos los flujos futuros.

T16 no modifica el Product Backlog, las estimaciones ni las fechas de planificación. No registra horas efectivas. T16 y HU-I2-03 permanecen In Progress hasta aceptación; issue #17 y PR #23 se mantienen abiertas. No se inició T17.

## Comandos reproducibles

Con PostgreSQL disponible y variables de conexión configuradas:

```sh
python manage.py migrate --noinput
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test --verbosity 2
```
