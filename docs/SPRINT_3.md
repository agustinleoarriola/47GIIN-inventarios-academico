# Sprint 3 — Planificación de la Iteración 3

**Estado:** planificación revisada e integrada en `main` mediante PR #36 (merge `68c0d1e`). Las decisiones funcionales y las estimaciones fueron aceptadas por el estudiante; no se presenta como aprobación docente. T18 comenzó en una rama independiente el 09/12/2026.
**Línea base:** 10/12/2026–23/12/2026 (se conserva).  
**Previsión:** 38 horas académicas; no son horas efectivamente trabajadas.  
**Vista:** [Sprint 3 · Planificación](https://github.com/users/agustinleoarriola/projects/1/views/5).  
**Product Backlog:** [48 elementos aprobados](https://github.com/users/agustinleoarriola/projects/1/views/1).

## Objetivo e incremento

Completar el circuito académico de abastecimiento automatizado: gestión de datos de organización y proveedores, configuración de umbrales, generación y revisión de solicitudes internas, dos informes y un indicador estadístico. El alcance se limita a estas funcionalidades y no declara completados elementos PB que excedan el subconjunto implementado.

Se reutilizarán autenticación, permisos por organización, materias primas y presentaciones comerciales, recetas, libro de movimientos, saldo derivado, consumos transaccionales e idempotencia integrados en I1 e I2. Se usarán datos ficticios.

## Fechas y desviaciones

| Referencia | Fechas | Tratamiento |
|---|---|---|
| Línea base aprobada I3 | 10–23/12/2026 | Se conserva sin cambios. |
| Planificación formal actual | 10–23/12/2026 | 38 h previstas; pendiente de revisión independiente, no equivale a aprobación del profesor. |
| Plan tentativo anterior | 32 h iniciales | Revisado a 38 h para cinco historias y once tareas, aceptado por el estudiante. |

La propuesta se revisó al detallar criterios, integración, controles transaccionales y evidencias: +6 h frente a la estimación preliminar. No registra horas reales ni actividad de implementación. Las fechas e historial de I1/I2 no se reescriben.

## Historias de usuario

### HU-I3-01 — Gestión de organización y proveedores
Como usuario autorizado, quiero consultar los datos de mi organización y gestionar los proveedores que utiliza el equipo para disponer de información consistente en el abastecimiento interno.

Criterios: Responsable y Administración pueden consultar los datos de su propia organización; solo Administración, con membresía activa en esa organización, puede editarlos o desactivarlos; el alta de una organización exige el permiso global explícito `organization.create` (Django: `access.create_organization`), que no se deriva de una membresía. Crear una organización no crea membresías ni asigna perfiles. Responsable puede gestionar proveedores; Administración puede consultarlos sin modificarlos. Las bajas son lógicas cuando existan referencias históricas; autorización server-side y aislamiento organizativo; proveedor opcional en cada presentación comercial; compatibilidad con datos existentes; sin precios, compras, facturación ni recepción.

### HU-I3-02 — Umbrales y generación de solicitudes
Como responsable de barra, quiero configurar mínimos, objetivos y presentaciones de reposición para que se propongan cantidades coherentes cuando el stock caiga bajo mínimo.

Criterios: configuración por organización/materia prima activa; objetivo estrictamente mayor que mínimo; presentación activa y dimensionalmente compatible; bajo mínimo significa saldo < mínimo; solo después de consumo confirmado generar solicitud; cálculo Decimal hasta objetivo y redondeo al múltiplo superior del paquete; una única solicitud Pendiente por organización y materia prima, actualizada con historial; sin creación por consumos rechazados, rollback o reintentos idempotentes.

### HU-I3-03 — Actualización y revisión de solicitudes
Como responsable de barra, quiero revisar solicitudes internas y conservar su historial para decidir si quedan aprobadas o rechazadas sin efectuar compras externas.

Criterios: transiciones autorizadas Pendiente→Aprobada y Pendiente→Rechazada con actor/fecha; actualización de solicitudes Pendientes e historial; una solicitud Aprobada no se altera automáticamente ni después; una necesidad adicional posterior a una aprobación genera una alerta interna trazable asociada a la solicitud aprobada y al consumo que la origina, sin modificarla ni crear automáticamente otra solicitud que pueda duplicar cantidades ya autorizadas; el Responsable revisa explícitamente la alerta antes de iniciar, si procede, una solicitud separada; aislamiento organizativo.

### HU-I3-04 — Informes de inventario y reposición
Como responsable de barra, quiero consultar movimientos por producto/período y productos bajo mínimo con sus solicitudes relacionadas.

Criterios: filtros, columnas, orden, unidades y límites temporales definidos conforme a PB-015; movimientos muestran fecha, producto, tipo, cantidad/unidad y referencia disponible; informe de bajo mínimo muestra activo, unidad, saldo, mínimo y solicitud relacionada; excluir inactivos y sin configuración válida; consulta de solo lectura y aislada por organización.

### HU-I3-05 — Indicador de inventario
Como responsable de barra, quiero ver el número de materias primas activas bajo mínimo.

Criterios: contar únicamente productos activos con configuración válida y saldo < mínimo; excluir inactivos y sin configuración; coincidir con el conjunto del informe bajo los mismos filtros y momento; solo lectura, con autorización de servidor y aislamiento por organización.

## Tareas técnicas

| Tarea | Issue | Historia | PB | Dependencias | Estimación |
|---|---:|---|---|---|---:|
| T18 — CRUD de datos generales de organización | [#25](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/25) | HU-I3-01 | PB-021 | Organization/membresía I1 | 3 h |
| T19 — CRUD de proveedores | [#26](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/26) | HU-I3-01 | PB-023 | T18; catálogo actual | 4 h |
| T20 — Configurar mínimos, objetivos, presentación y proveedor opcional | [#27](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/27) | HU-I3-02 | PB-025 | Catálogo, unidades y saldos I2; T19 es dependencia previa solo para asociar proveedor a la presentación | 4 h |
| T21 — Modelar solicitudes, estados e historial | [#28](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/28) | HU-I3-02 | PB-011 | Movimientos I2; T20 | 3 h |
| T22 — Generar solicitudes tras consumo confirmado | [#29](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/29) | HU-I3-02 | PB-033 | T15/T16 integradas, T20–T21 | 5 h |
| T23 — Actualizar, alertar y revisar solicitudes | [#30](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/30) | HU-I3-03 | PB-034, PB-035, PB-036 | T21–T22 | 5 h |
| T24 — Informe de movimientos | [#31](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/31) | HU-I3-04 | PB-037, PB-015 | T14, T17 | 3 h |
| T25 — Informe de productos bajo mínimo | [#32](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/32) | HU-I3-04 | PB-038, PB-015 | T20–T22 | 3 h |
| T26 — Indicador de productos bajo mínimo | [#33](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/33) | HU-I3-05 | PB-039, PB-015 | T20, T25 | 1 h |
| T27 — Navegación e integración del circuito | [#34](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/34) | Común | PB-021, PB-023, PB-025, PB-033–PB-039 | T18–T26 | 2 h |
| T28 — Pruebas integradas y evidencias | [#35](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/35) | Común | PB-044, PB-047, PB-017 | T18–T27 | 5 h |
| **Total** | | | | | **38 h** |

Distribución: HU-I3-01 = 7 h; HU-I3-02 = 12 h; HU-I3-03 = 5 h; HU-I3-04 = 6 h; HU-I3-05 = 1 h; Común = 7 h. Las tareas comunes se contabilizan una sola vez.

## Reglas y límites

- Incluir en T20 la asociación opcional de proveedor a CommercialPresentation mediante referencia nullable; T19 debe estar completada antes de esa parte. Conservar filas previas con proveedor nulo y compatibilidad de datos I1/I2.
- Aplicar baja lógica cuando borrar físicamente rompa referencias históricas.
- Bajo mínimo significa saldo estrictamente menor que mínimo; igualdad no dispara solicitud.
- Objetivo > mínimo; materia prima activa y presentación activa compatible.
- Solicitud solamente tras consumo confirmado y bajo límite transaccional coherente con preparación, snapshots y movimientos.
- Cálculo Decimal: cubrir déficit hasta objetivo y redondear al múltiplo comercial superior; validar representabilidad antes de guardar.
- Máximo una Pendiente por organización/materia prima. Actualizaciones conservan eventos históricos.
- Estados Pendiente, Aprobada y Rechazada; transición autorizada con actor y fecha. Aprobada inmutable. Una necesidad posterior genera una alerta interna trazable, pero nunca modifica la aprobada ni crea otra solicitud automáticamente.
- Sin compras externas, órdenes, recepción física, precios ni facturación.
- Informes e indicador de solo lectura y consistentes. Autorización server-side e aislamiento organizativo.

## Casos de aceptación previstos PT-I3-01–PT-I3-14

Son pruebas planificadas, aún no ejecutadas. Registrar para cada ejecución fecha auténtica, commit, entorno, comandos, resultados, incidencias y evidencia. Utilizar PostgreSQL real y datos ficticios.

| ID | Escenario y comprobación |
|---|---|
| PT-I3-01 | CRUD de organización y proveedores, permisos, aislamiento y baja lógica con referencias. |
| PT-I3-02 | Compatibilidad I1/I2: migrar base nueva y datos existentes; proveedor opcional nulo conserva presentaciones y conversiones. |
| PT-I3-03 | Límites de umbral: saldo mayor, igual y justo inferior; solo el último genera necesidad. Excluir inactivos y configuración ausente/inválida. |
| PT-I3-04 | Configuración: rechazar objetivo ≤ mínimo, materia prima inactiva, presentación inactiva/incompatible o decimal no representable; sin escrituras parciales. |
| PT-I3-05 | Redondeo por paquetes: déficit múltiplo exacto y no múltiplo; cubrir objetivo y redondear al paquete superior con Decimal, sin float. |
| PT-I3-06 | Solo consumo confirmado: un consumo que cruza umbral genera solicitud; rollback/fallo de generación revierte el flujo conjunto; rechazar consumos no confirmados, replays y movimientos ajenos. |
| PT-I3-07 | Unicidad, idempotencia y concurrencia: reintento no duplica; consumos simultáneos producen como máximo una Pendiente coherente usando conexiones PostgreSQL independientes. |
| PT-I3-08 | Evolución Pendiente: consumo adicional recalcula, conserva eventos y registra anterior/nuevo, actor, fecha y origen. |
| PT-I3-09 | Estados y aprobación: validar transiciones y permisos; Aprobada no cambia; una nueva necesidad crea alerta interna trazable. |
| PT-I3-10 | Informe de movimientos: filtros, columnas, unidades/signos/referencias, límites de fecha inclusivos, permisos y aislamiento; lectura sin mutaciones. |
| PT-I3-11 | Informe e indicador de bajo mínimo: conjunto y conteo coinciden; igualdad se excluye; inactivos y configuración inválida/ausente no cuentan. |
| PT-I3-12 | Aislamiento y autorización integral en URLs, POST y filtros manipulados para organización/proveedor/configuración/solicitudes/reportes. |
| PT-I3-13 | Integridad histórica: bajas lógicas conservan referencias, eventos reconstruibles; consultas no cambian libro, saldos ni solicitudes. |
| PT-I3-14 | Regresión I1/I2/I3, migración base nueva y datos existentes, Django check, ausencia de migraciones pendientes, instalación reproducible, Actions PostgreSQL 17.12 y evidencias reales. |

## Definition of Done propuesta

Cada tarea o historia solo podrá marcarse Done cuando todos sus criterios de aceptación obligatorios estén verificados y documentados; si queda uno pendiente, deberá permanecer abierta/en el estado de trabajo o revisión correspondiente, y la historia no podrá cerrarse. Compatibilidad I1/I2 y migraciones comprobadas; aislamiento y permisos server-side; validación dimensional y Decimal/NUMERIC; solicitud tras consumo confirmado bajo atomicidad, idempotencia y concurrencia PostgreSQL; fronteras y redondeo de paquetes; estados y auditoría con aprobación inmutable y alertas trazables; informes/indicador consistentes y sin efectos; suite completa y checks reales; GitHub Actions con PostgreSQL 17.12; ER, roles, trazabilidad, README y evidencias actualizados; solo datos ficticios y horas efectivas observadas. Las issues quedan abiertas y en Todo hasta aceptación. Esta planificación no inicia implementación ni cierra los PB completos.

## Registro de revisión independiente de la planificación (09/12/2026)

La revisión solicitó precisar la lectura y escritura por perfil sobre organización, proveedores y configuraciones de reposición, hacer explícita la autorización global de alta de organizaciones y conservar la regla de alertas internas ante necesidades posteriores a solicitudes aprobadas. Se incorporaron estas decisiones en la matriz de roles y en HU-I3-01; se documentó que `organization.create` se materializará en Django como `access.create_organization`, asignado explícitamente y nunca inferido de una membresía. HU-I3-03 y las reglas de T22/T23 mantienen que una necesidad adicional posterior a una aprobación genera una alerta interna trazable, sin alterar la solicitud aprobada ni crear automáticamente otra solicitud. También se conserva la definición de Done reforzada y la separación de permisos de lectura/escritura.

La revisión es documental y no equivale a aprobación docente. La línea base 10–23/12/2026, las cinco historias, once tareas y 38 horas permanecen intactas. La documentación se integra mediante la PR #36; el desarrollo de T18 comienza después de esta integración y conserva su fecha efectiva de inicio.

## Riesgos y seguimiento diario

| Riesgo | Respuesta |
|---|---|
| 38 h dentro de la línea base con desvíos acumulados | Revisar avance/bloqueos a diario; elevar propuestas fechadas sin cambiar la línea base. |
| Carrera entre consumos y solicitudes | Transacción única, bloqueos deterministas y prueba concurrente PostgreSQL. |
| Compatibilidad del proveedor opcional | Migración compatible, prueba con datos previos y base nueva. |
| Precisión dimensional y redondeo | Reutilizar Decimal, comprobar límites y representabilidad previa a persistencia. |
| Aprobación e historial | Eventos auditables; solicitudes aprobadas inmutables. |
| Datos incompletos en informes | Excluir inactivos/configuración inválida y fijar columnas/filtros. |

Cada día se reflejará en Projects solo progreso respaldado; registrar bloqueos/decisiones con fecha y horas solo si se midieron. La revisión documental no implica aprobación docente. El inicio efectivo de T18 el 09/12/2026 se registra como hecho y no modifica la línea base 10–23/12/2026.


## Registro de cierre técnico I3 · 16/12/2026

T28 fue aceptada independientemente, integrada en main mediante merge commit a4af83f996647abc409f949cc3a8669b4669d862 y la issue #35 cerrada tras 194/194 pruebas posintegración en PostgreSQL 17.12, checks/migraciones, Playwright y SonarCloud Quality Gate aprobado. El análisis posintegración de Sonar muestra 19 issues nuevas según su período base frente a 0 en el análisis de PR; al no disponer del detalle no se atribuyen a esta iteración, y quedan para revisión. La regularización del estado en GitHub Projects queda pendiente de acceso.

El cierre técnico de I3 se registra con fecha efectiva 16/12/2026. Se preservan cinco historias, once tareas, 38 h estimadas y la línea base original 10–23/12/2026. No se registraron horas efectivas no medidas y no se declara completado el Product Backlog de 48 elementos.
