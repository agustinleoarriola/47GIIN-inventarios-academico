# T28 · Resultados de Fase C — Validación funcional y concurrencia

**Rama:** `feature/t28-integrated-validation` · **commit de pruebas:** `d35945a6b2ae38526745010476f1b4d42b315e7d`. **Entorno CI:** Ubuntu 24.04, Python 3.12.14, Django 5.2.19, PostgreSQL 17.12. Estimación original de T28: 5 h; esfuerzo efectivo no medido. Esta fase no cierra T28 ni I3.

## Ejecución

La [CI integrada 49714409409](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49714409409) terminó satisfactoriamente: **194/194 pruebas en 41,183 s**. Ejecutó migraciones, `Django check` sin incidencias y `makemigrations --check --dry-run` sin cambios pendientes. La suite contiene las 192 pruebas previas y dos nuevas comprobaciones T28; se preservaron las pruebas T25 de solicitudes rechazadas y de acceso/aislamiento.

El run corresponde al commit de código indicado. Los commits documentales posteriores no alteran las pruebas.

## Correcciones de cobertura T25

- `test_no_request_and_request_priority` ahora configura una materia activa bajo mínimo sin solicitud y comprueba que la fila aparece con `request is None`. Comprueba asimismo que saldo 5.000 ml con mínimo 4.500 ml queda excluido.
- `test_status_priority_and_latest_rejected_are_deterministic` crea consumos y solicitudes con `register_preparation`, `create_request` y `review_request`. Demuestra una sola fila por materia, selección de la Rechazada más reciente si no hay otros estados, prioridad de Pendiente sobre solicitudes terminales, selección de la Aprobada más reciente y prioridad de Aprobada sobre una Rechazada posterior. Conserva eventos de cada transición.
- `test_administration_external_exclusion_and_read_only` compara snapshots completos de movimientos, solicitudes, eventos, alertas y saldos antes/después de leer con Responsable y Administración. Parte de datos persistidos, incluyendo una solicitud Aprobada, sus eventos y una alerta; también comprueba una materia externa configurada y bajo mínimo, Bartender denegado y aislamiento 404.

### Consistencia concurrente del informe real

`test_report_snapshot_stays_consistent_during_concurrent_write` ejecuta la vista real mediante Django Client. Dos hilos identifican conexiones PostgreSQL independientes con distintos `pg_backend_pid()`. La lectura establece su snapshot Repeatable Read y calcula el saldo; entonces, otra conexión, mediante servicios autorizados, modifica la configuración, registra un movimiento y crea una solicitud con su evento antes de que la vista consulte la solicitud relacionada.

La respuesta conserva un único estado coherente anterior a la escritura (mínimo 1.000, saldo 999, sin solicitud); al terminar, la base refleja el estado nuevo (mínimo 999, saldo 1.000 y solicitud persistida). La prueba SQL de aislamiento anterior se conserva y no se presenta como sustituto de esta prueba del endpoint.

## Matriz de los 14 casos PT-I3

La suite completa pasó sobre el mismo commit y entorno descritos arriba. El resultado valida sus comprobaciones automatizadas existentes; no equivale por sí solo a un único recorrido visual integral.

| Caso | Pruebas ejecutadas | Resultado y límite restante |
|---|---|---|
| PT-I3-01 · CRUD organización/proveedor, permisos, aislamiento y referencias | `test_organizations.py`, `test_suppliers.py`, `test_replenishment.py` | Suite satisfactoria; pruebas directas por módulos. Recorrido visual global pendiente. |
| PT-I3-02 · Migración limpia y compatibilidad I1/I2; proveedor opcional | `test_t18_migration_compatibility.py`, `test_supplier_migration.py`, migración CI | Satisfactorio en instalación limpia y pruebas de preservación. No se modifican datos reales externos. |
| PT-I3-03 · Umbrales, exclusiones y necesidad estricta | `test_replenishment.py`, `test_automatic.py`, `test_low_stock.py` | Satisfactorias; incluyen límites, no configuradas/suspendidas/inactivas y bajo mínimo sin solicitud. |
| PT-I3-04 · Validez de configuración, compatibilidad y representabilidad | `test_replenishment.py` | Suite satisfactoria; validaciones y no persistencia de configuración inválida. |
| PT-I3-05 · Redondeo por presentación usando Decimal | `test_automatic.py`, `apps.units.tests` | Satisfactorias por regresión; sin conversión float. |
| PT-I3-06 · Consumo confirmado, replay y rollback conjunto | `preparations/tests.py`, `test_automatic.py` | Satisfactorias por regresión, incluidos rechazos, replays y fallos transaccionales. |
| PT-I3-07 · Unicidad, idempotencia y concurrencia de consumos | `PreparationConcurrencyTests`, `test_automatic.py` | Satisfactorias mediante conexiones PostgreSQL independientes. |
| PT-I3-08 · Cantidad Pendiente e historial auditable | `RequestTests`, `test_automatic.py` | Satisfactorias; eventos conservan anteriores/nuevos, actor y consumo origen. |
| PT-I3-09 · Estados, revisión, aprobación inmutable y alertas | `test_reviews.py`, `RequestTests`, `test_automatic.py` | Satisfactorias por regresión; se conserva distinción entre aprobado y alerta. |
| PT-I3-10 · Informe de movimientos | `apps/inventory/test_report.py` | Filtros, fechas, permisos, aislamiento y solo lectura pasan. Playwright y captura específica siguen para Fase visual. |
| PT-I3-11 · Informe de stock bajo e indicador | `test_low_stock.py` | Límites, consistencia real concurrente, prioridades, coincidencia indicador/informe y lectura sin efectos pasan. Playwright/capturas pendientes. |
| PT-I3-12 · Autorización server-side y aislamiento | Pruebas de rutas de Access, Catalog, Replenishment e Inventory | Suite satisfactoria para GET/POST, perfiles, organización y filtros; el menú no sustituye controles de servidor. |
| PT-I3-13 · Integridad histórica y consultas sin efectos | `test_organizations.py`, `RequestTests`, nuevas/previas pruebas de `test_low_stock.py` | Satisfactorias; snapshots no cambian movimientos, saldos, solicitudes, eventos ni alertas. |
| PT-I3-14 · Regresión, migraciones, checks y PostgreSQL | Todas las 194 pruebas; checks de CI | 194/194, Django check limpio y sin migraciones pendientes en PostgreSQL 17.12. La validación visual integral permanece pendiente. |

## Incidencias y límites

El [check posintegración de SonarCloud 153132721517](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/153132721517) fue confirmado satisfactorio por Agustín para el merge de T27. Esta fase no ejecutó un análisis Sonar nuevo en la rama T28.

El workflow visual I1 se inició automáticamente por el filtro de rutas al cambiar `apps/inventory/test_low_stock.py`: [run 49714409485](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49714409485) falló en “Saltar al contenido” (`to_be_focused`, elemento no enfocado/encontrado). No se cambió la interfaz ni se repitió esta comprobación: la revisión y las evidencias visuales específicas corresponden a la siguiente fase, según la instrucción de no iniciarla aquí. No se considera evidencia funcional fallida de T25 ni se declara resuelta la incidencia.

Las capturas auténticas del informe de movimientos (T24), stock bajo (T25) e indicador (T26), el recorrido visual integrado por perfil y la investigación de las incidencias históricas de SonarCloud siguen pendientes. T28 e I3 permanecen abiertos; no se integró ningún cambio de T28.


## Fase D · Validación visual integrada

Esta sección actualiza las anotaciones anteriores que dejaban la fase visual pendiente. T28 sigue abierta; no se inicia la fase E ni se cierra I3.

### Regresión del skip link

El [run 49714409485](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49714409485) mostraba que, tras hacer clic en “Inicio”, el foco seguía sobre ese enlace y Tab no enfocaba .skip-link. Era un origen de foco incorrecto en el orden de la prueba, no un fallo del enlace accesible: se espera la carga, se limpia el foco previo y se conservan las dos aserciones (.skip-link recibe foco con Tab y Enter lleva el foco a #main-content). La regresión pasó en [49716573121](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49716573121).

### Validación integrada

La [suite PostgreSQL 17.12 y regresiones Playwright](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49718751903) pasó **194/194 pruebas en 37,463 s**. Django check no detectó incidencias y makemigrations --check --dry-run no encontró cambios. También pasaron los recorridos T18–T20. El recorrido I1 de autenticación, navegación y foco pasó en el run de regresión visual anterior; el recorrido I2/I3 de preparación y reposición se ejecutó en la batería integrada T28.

El [recorrido integrado y las capturas](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49718751868) corresponden al commit b5680cf883b4703321353d1990ee2c31d189a7a7, con datos sintéticos en PostgreSQL. Recorre por interfaz la configuración (mínimo 1.980 ml, objetivo 2.000 ml, presentación de 700 ml), 11 preparaciones de Bartender, revisión de Responsable e historial/alerta, informe filtrado, stock bajo e indicador. Se verificaron 1.930 ml tras el primer consumo; 1.230 ml al final; solicitud Aprobada de 700 ml; alerta adicional de 700 ml revisada; 12 movimientos filtrados (un movimiento inicial y 11 consumos), una fila de stock bajo y valor de indicador 1. Administración recorrió sus pantallas de consulta sin acciones de escritura; se verificaron tres denegaciones 403 al Bartender.

### Comparación y evidencias

Se conservaron **13 capturas PNG originales, sin retoque**, en el artefacto [evidencias-t28-12 (ZIP)](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49718751868/artifacts/16962694840), disponible hasta el 16/03/2027. Incluye los informes de movimientos, stock bajo e indicador en escritorio (1365×900) y móvil (390×844), antes y después de T27, y la pantalla posterior de historial/alerta.

La comparación anterior usa la instalación aislada del commit T26 previo a T27 [d28d15534498572021d02c0a6151418440cbe2af](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/d28d15534498572021d02c0a6151418440cbe2af); la posterior usa el commit T28 indicado arriba. Ambos servidores accedieron al mismo conjunto de datos sintéticos en una base efímera. resultados.json dentro del artefacto conserva commit, cantidades, perfiles, número de filas y lista de capturas. No se modificaron funcionalidades ni permisos de producción.
