# Trazabilidad y validación de I3

**Estado:** matriz de seguimiento; T18 en desarrollo en `feature/t18-organization-crud`; PT-I3-01 parcialmente cubierto por sus regresiones T18, los demás casos I3 siguen previstos.
**Línea base:** 10–23/12/2026. **Estimación revisada:** 38 h.  
**Vista:** [Sprint 3 · Planificación](https://github.com/users/agustinleoarriola/projects/1/views/5).

## Historias, tareas y Product Backlog

| Historia | Tareas / issues | PB | Estimación |
|---|---|---|---:|
| HU-I3-01 — Organización y proveedores | T18 / [#25](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/25), T19 / [#26](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/26) | PB-021, PB-023 | 7 h |
| HU-I3-02 — Umbrales y solicitudes automáticas | T20 / [#27](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/27), T21 / [#28](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/28), T22 / [#29](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/29) | PB-025, PB-011, PB-033 | 12 h |
| HU-I3-03 — Actualización y revisión | T23 / [#30](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/30) | PB-034, PB-035, PB-036 | 5 h |
| HU-I3-04 — Informes | T24 / [#31](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/31), T25 / [#32](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/32) | PB-037, PB-038, PB-015 | 6 h |
| HU-I3-05 — Indicador | T26 / [#33](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/33) | PB-039, PB-015 | 1 h |
| Común — Integración/verificación | T27 / [#34](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/34), T28 / [#35](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/35) | PB-017, PB-021, PB-023, PB-025, PB-033–PB-039, PB-044, PB-047 | 7 h |
| **Total** | **11 tareas** | | **38 h** |

Las dependencias son precedencia planificada, no dependencias automáticas de GitHub.

## Matriz de criterios y casos

| Criterio | Tareas | Casos |
|---|---|---|
| CRUD organización/proveedor y bajas lógicas | T18–T19 | PT-I3-01, PT-I3-13 |
| Lectura org por Responsable/Admin; escritura org solo Admin; alta global `access.create_organization` explícita y sin membresía automática | T18 / [#25](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/25) | PT-I3-01, PT-I3-12 |
| Responsable gestiona proveedores/configuración; Administración consulta sin modificar | T19–T20 | PT-I3-01, PT-I3-04, PT-I3-12 |
| Proveedor opcional en presentación y legado I1/I2 | T19–T20 (T19 previo a la asociación en T20) | PT-I3-02, PT-I3-04, PT-I3-14 |
| Umbral saldo < mínimo; exclusiones | T20, T25, T26 | PT-I3-03, PT-I3-11 |
| Objetivo mayor; presentación activa/compatible | T20 | PT-I3-04 |
| Decimal y redondeo superior por paquete | T20, T22 | PT-I3-05 |
| Solo consumo confirmado; atomicidad y rollback | T21–T22 | PT-I3-06 |
| Una Pendiente, idempotencia, concurrencia | T21–T22 | PT-I3-07 |
| Actualización Pendiente e historial | T23 | PT-I3-08 |
| Estados/permisos, aprobación inmutable, alerta sin nueva solicitud automática | T23 | PT-I3-09 |
| Informe de movimientos: filtros/columnas/periodo | T24 | PT-I3-10 |
| Informe e indicador consistentes | T25–T26 | PT-I3-11 |
| Aislamiento y autorización server-side | T18–T27 | PT-I3-01, 04, 09–12 |
| Historial ante bajas lógicas | T18–T23 | PT-I3-01, 08, 13 |
| T18: permiso directo de alta, ORM estable, aislamiento, acceso del creador sin membresía y migración con datos I1/I2 | T18 / [#25](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/25) | `apps.access.test_organizations` y `apps.access.test_t18_migration_compatibility`; pendiente de ejecución PostgreSQL en el Actions correctivo |
| Regresión, migraciones, Definition of Done y evidencias | T28 | PT-I3-02, 14 |

## Desviaciones documentadas respecto a la planificación tentativa

No se edita ni reestima ningún PB original. El backlog conserva sus 48 elementos. La planificación tentativa v0.6 ubicaba PB-021 en I1 núcleo candidato y PB-023/PB-025 en la reserva de I1; ahora se proponen para I3. PB-011 figuraba en I2 por validar y se incorpora a I3. La especificación funcional pendiente de PB-015 se incluye expresamente en T24–T26. Esta es una reasignación de trabajo propuesta para la iteración, no una modificación del alcance aprobado ni una declaración de PB completo.

Las 11 tareas vinculan trabajo a PB existente; no crean copias de las 48 entradas. Estimaciones previas de I1/I2 y fechas históricas permanecen intactas.

## Estado de aceptación

PT-I3-01–PT-I3-14 están previstos y aún no ejecutados. Documentar ejecución futura con fecha, commit, entorno, comandos, resultado real e incidencia. Ninguna tarea o historia puede marcarse Done mientras conserve criterios obligatorios pendientes. Las 38 h son estimaciones, no esfuerzo realizado. Véase [Definition of Done y límites](SPRINT_3.md#definition-of-done-propuesta).

## Cobertura parcial de T19 · PB-023

| Caso | Alcance de T19 | Pendiente |
|---|---|---|
| PT-I3-01 | Alta, listado, consulta, edición y baja lógica del proveedor. | Asociación a presentación en T20. |
| PT-I3-12 | Comprobación del perfil, membresía, organización y pertenencia en rutas directas y formularios de proveedores. | Autorización en configuración y procesos posteriores. |
| PT-I3-13 | Identidad, código y fila del proveedor conservados tras desactivar. | Referencias reales desde presentaciones y solicitudes cuando existan. |

La ejecución y sus referencias se recogen en [Resultados T19](RESULTADOS_T19.md).

## T20 · PB-025 · HU-I3-02

| Caso | Verificación de T20 | Límite |
|---|---|---|
| PT-I3-01 | Asignación opcional del proveedor propio activo y consulta de la referencia tras baja. | Complementa el CRUD aceptado en T18/T19. |
| PT-I3-02 | Presentaciones heredadas con proveedor nulo, equivalencias conservadas. | Regresión integral del incremento pendiente. |
| PT-I3-04 | Umbrales exactos, objetivo superior al mínimo y presentación activa propia compatible. | El caso de configuración termina en la persistencia íntegra de los valores. |
| PT-I3-12 | Permisos, pertenencia, roles y POST directo de configuración. | Cobertura parcial de las rutas de I3. |
| PT-I3-13 | Conservación de referencias tras bajas y suspensión de configuraciones. | Historial de solicitudes pendiente. |

La evidencia y la evaluación de HU-I3-01 se registran en [Resultados T20](RESULTADOS_T20.md).

## T21 · PB-011 · HU-I3-02 y HU-I3-03

| Caso | Cobertura parcial de T21 | Pendiente |
|---|---|---|
| PT-I3-07 | Unicidad de la Pendiente por organización y materia bajo dos transacciones concurrentes. | Generación tras consumo e idempotencia del flujo completo (T22). |
| PT-I3-08 | Cambio explícito de cantidad con consumo y movimiento trazables, valores anteriores y nuevos y confirmación atómica. | Actualización operativa de la Pendiente (T22/T23). |
| PT-I3-09 | Ambas transiciones terminales, actor y fecha; bloqueo de cambios y reaperturas. | Pantalla de revisión y tratamiento de necesidades posteriores (T23). |
| PT-I3-12 | Autorización en servicios, pertenencia organizativa y separación del actor del consumo. | Navegación, consulta y revisión por perfil en el circuito integrado. |
| PT-I3-13 | Instantánea de presentación, FK protegidas, eventos por versión y conservación de datos anteriores. | Seguimiento integrado de solicitudes y alertas posteriores. |

La tarea compartida se estima una sola vez (3 h). Véanse las [evidencias T21](RESULTADOS_T21.md).

## T22 · PB-033 · HU-I3-02

| Caso | Cobertura de este incremento |
|---|---|
| PT-I3-03 | Configuración válida y saldo estrictamente inferior; pruebas por encima, en el mínimo y una millonésima por debajo. |
| PT-I3-05 | Conversión de litros a mililitros, múltiplos exactos y superiores, máximo representable y desbordamiento. |
| PT-I3-06 | Solo el consumo confirmado evalúa; rechazo, movimiento independiente y rollback conjunto. |
| PT-I3-07 | Replay idempotente y dos recetas concurrentes que comparten materia; una única Pendiente. |
| PT-I3-08 | Recalcular y registrar el cambio real, manteniendo el envase histórico. Parcial para la gestión operativa de T23. |
| PT-I3-09 | Cobertura parcial: aprobación conservada y alerta por déficit adicional. Revisión operativa pendiente de T23. |
| PT-I3-12 | Cobertura parcial: SYSTEM se selecciona internamente y se mantienen los permisos de T21. Rutas futuras pendientes. |
| PT-I3-13 | Cobertura parcial: consumo, movimiento, evento e instantánea identificables y alerta enlazada; circuito integral posterior pendiente. |

[Ejecuciones, decisiones y evaluación de HU-I3-02](RESULTADOS_T22.md).

## T23 · HU-I3-03

PT-I3-08 y PT-I3-09 incorporan la consulta del historial y la revisión explícita del déficit adicional sin duplicar cantidades aprobadas. PT-I3-12 cubre el acceso por perfil y organización en las rutas de revisión. PT-I3-13 permite seguir consumo, movimiento, solicitud y decisión sobre la alerta. La aceptación independiente del incremento está pendiente. [Pruebas y evidencias](RESULTADOS_T23.md).

## T24 · Informe de movimientos

PB-015 y PB-037: consulta por materia prima y período con límites inclusivos, signos, unidades, origen, orden descendente, autorización por perfil y aislamiento organizativo. Cobertura de filtros, fechas límite, entradas inválidas y lectura sin efectos en la PR #44.


## T24 · Informe de movimientos

PB-015/PB-037: consulta histórica filtrable por materia y período, fechas inclusivas Europe/Madrid, signos, unidad, tipo, referencia y orden descendente. Cobertura de límites, fechas inválidas, aislamiento, perfiles y consulta sin efectos.


T24 validación final: cantidades localizadas, libro inmutable, aislamiento 404 y movimientos externos excluidos por organización. Se amplían pruebas de límites, permisos, fechas y consulta sin efectos.


T24 final: 178 pruebas PostgreSQL y regresión visual CI satisfactorias sobre 122b7c3. SonarCloud: Quality Gate aprobado, cero Security Hotspots y una incidencia nueva no detallada por el conector, registrada como pendiente de mantenibilidad. La evidencia Playwright disponible es I1; queda pendiente una captura específica del informe T24.


## T25 · Informe de stock bajo

PB-038/PB-015: consulta de materias activas configuradas cuyo saldo derivado es estrictamente inferior al mínimo, con solicitud relacionada sin duplicados, permisos e aislamiento. Casos integrales pendientes de validación CI.


T25: la estrategia de lectura usa REPEATABLE READ sin bloqueo de materias para observar configuración, saldo y solicitudes en una misma lectura. Cubre umbrales, configuración válida, prioridad de solicitudes, permisos, aislamiento y lectura sin efectos. La evidencia Playwright específica se mantiene en T28.


T25 cerrada con aceptación independiente, 185/185 pruebas PostgreSQL 17.12, check y migraciones satisfactorios, regresión visual y SonarCloud aprobado. La prueba de conexiones independientes verifica aislamiento PostgreSQL, no concurrencia del endpoint. Prueba concurrente del informe y Playwright específico permanecen en T28.

## T26 · Indicador de inventario

PB-039/PB-015: conteo de las mismas filas de T25, con permisos por perfil, aislamiento organizativo y enlace al informe. Incluye cero, valores positivos, mínimo igual, configuración inválida, lectura sin efectos y comparación directa con las filas del informe. Resultados de CI pendientes de acreditar.

Validación T26 sobre 5dabc7c: 187/187 pruebas PostgreSQL 17.12; dos específicas del indicador y regresión T24/T25. Las específicas comprueban cero/positivo, igualdad con filas del informe, umbral igual, materia inactiva, permisos, aislamiento y lectura sin efectos. La regresión T25 cubre configuración suspendida, materia externa persistida e integridad histórica. Quality Gate y regresión visual satisfactorios. Playwright específico de informes pendiente de T28.

## T27 · Interfaz y navegación

Respuesta a la observación docente APROBADO (10/12/2026): plantilla/nav compartidos, CSS existente, rutas Django nombradas, contexto de organización/perfil y permisos visibles por rol. La restricción de las vistas antiguas de I1 a la organización demo se documenta y se ocultan sus enlaces fuera de ese contexto. Los accesos directos continúan autorizándose en servidor.

La ejecución Playwright [49698678930](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49698678930) falló inicialmente por dos controles de cierre de sesión en `protected_test`; se retiró el formulario redundante. La navegación y los tests se corrigieron, conservando las verificaciones existentes.

Validación final del código [04aba757525e24e40ea43687a6fbe0aeaed33d29](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/04aba757525e24e40ea43687a6fbe0aeaed33d29): [CI 49708189767](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49708189767) aprobada; 192/192 en PostgreSQL 17.12, 33,989 s, check sin incidencias y sin migraciones pendientes. [Playwright 49709146786](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49709146786) satisfactorio con recorridos de los tres perfiles, teclado, permisos y capturas auténticas [artefacto 16958542580](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49709146786/artifacts/16958542580). SonarCloud Quality Gate aprobado, 0 incidencias nuevas y 0 Security Hotspots; cobertura reportada en código nuevo: 0,0 %.

El check no expone la clave de la incidencia histórica de accesibilidad, así que no se atribuye resolución por clave. Se verifican el enlace de salto enfocable y su foco mediante Playwright. La identificación final de la incidencia histórica, la auditoría completa de accesibilidad, la batería visual integral y el seguimiento de cobertura permanecen para T28. PR #47 queda abierta para revisión independiente.


## Reconciliación final I3 — Fase F de T28 (16/12/2026)

La evaluación por caso se consolida en [RESULTADOS_I3.md](RESULTADOS_I3.md), con prueba, commit validado y evidencia individual para PT-I3-01…PT-I3-14. Este cierre técnico mantiene separadas aceptación independiente, estado de GitHub Projects e integración final de T28.

- T18–T27 permanecen como incrementos aceptados según sus registros; el estado antiguo “pendiente” en sus informes es una fotografía histórica.
- T28/PR #48 permanece en revisión independiente; sus resultados de Fase F no cierran la issue #35 ni la iteración.
- Cobertura coverage.py: 95 % conjunto de sentencias y ramas para el alcance configurado `apps` y `config`; 4.913 sentencias, 172 no cubiertas, 622 ramas, 94 parciales. La cifra no representa solo código nuevo.
- “Coverage on New Code” de SonarCloud: 0,0 % reportado por análisis automático sin importación externa del XML. No equivale a una medición coverage.py de código nuevo. Se documenta como limitación, sin falsear ni excluir código.
- SonarCloud en el análisis actual de PR: Quality Gate aprobado, cero incidencias nuevas y cero Security Hotspots. El T18 python:S3752 sobre organization_list/organization_detail fue una incidencia de métodos HTTP y se resolvió restringiendo las vistas a GET/HEAD. La anotación histórica de accesibilidad en organization_form.html usa la clave AaJcohru7mhT4IzxbDfF, pero no se ha establecido su regla Sonar exacta; se corrigió la semántica con output aria-live y prueba de navegador, sin afirmar cierre global por clave. T24 S3776 AaJvyL7IbOyaJPKosJI3 fue complejidad cognitiva y se refactorizó con pruebas. Las incidencias de mantenibilidad identificadas por anotaciones T18 se simplificaron en los scripts/código señalados en el registro de Fase E.
- La cobertura visual/capturas auténticas y el escenario integrado de 11 preparaciones se indexan en [RESULTADOS_T28.md](RESULTADOS_T28.md) y [RESULTADOS_I3.md](RESULTADOS_I3.md).

La línea base, 38 h estimadas, fechas originales y Product Backlog de 48 elementos no se reescriben. El esfuerzo real acumulado sigue sin medirse y no se marca como completado todo el Product Backlog.


### Resultado experimental final de Fase F

Validación sobre el árbol 6ca5b2f3a84e9b972c4b1dd0fb35e459ce6f6ed4, con código funcional 9eea642d6e2fca9b89dde47efaf7ec9e62248360: [CI 49799772696](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49799772696), 194/194 en PostgreSQL 17.12 en 42,668 s, Django check y migraciones satisfactorios; [Playwright I1 49799772750](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49799772750), [recorrido/capturas I3 49799772783](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49799772783), [SonarCloud 153428939116](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/153428939116) Quality Gate aprobado. 95 % coverage.py conjunto de sentencias y ramas en apps/config; Sonar new code 0,0 % por análisis automático sin importación XML. La matriz individual y DoD están en [RESULTADOS_I3.md](RESULTADOS_I3.md).


## Cierre técnico I3 y posintegración · 16/12/2026

Revisión independiente favorable T28 sobre 1fa90d96805b5d99d230c097f2e14fa15127f5ef; PR #48 integrada mediante merge commit a4af83f996647abc409f949cc3a8669b4669d862. Issue #35 cerrada tras validación posintegración.

- CI [49816344580](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49816344580): 194/194 en 43,060 s, PostgreSQL 17.12; check/migraciones satisfactorios.
- Playwright I1 [49816344385](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49816344385) y recorrido I3 [49816344381](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49816344381): satisfactorios.
- SonarCloud [153486895323](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/153486895323): Quality Gate aprobado y cero Security Hotspots. El análisis main enumera 19 incidencias “nuevas” por leak period; el análisis de PR fue 0. No están disponibles sus detalles en este entorno y no se atribuyen a T28. Cobertura de código nuevo Sonar sigue 0,0 % por ausencia de importación XML.
- T28 está técnicamente aceptada y cerrada. GitHub Projects no pudo actualizarse: el estado T28 → Done queda pendiente de regularización y verificación en el tablero.

I3 queda técnicamente cerrada a fecha efectiva 16/12/2026. Se conservan las cinco historias, once tareas, 38 h estimadas y línea base original 10–23/12/2026. Las horas efectivas no fueron medidas. El Product Backlog permanece en 48 elementos, sin declaración de completitud global.
