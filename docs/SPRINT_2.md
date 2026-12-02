# Sprint 2 — Planificación de la Iteración 2

**Estado:** propuesta operativa para revisión del tutor principal; todavía no aprobada.  
**Proyecto:** [GitHub Projects — Product Backlog](https://github.com/users/agustinleoarriola/projects/1).  
**Vista creada:** [«Sprint 2 · Planificación»](https://github.com/users/agustinleoarriola/projects/1/views/4). Configuración verificada el 01/12/2026 tras recargar: 10 entradas, filtro `sprint-académico:I2`, agrupación por Historia I2 y subtotales 3 + 5 + 8 + 3 = 19 h; los cambios persisten.

## Objetivo e incremento

Desarrollar el circuito básico de gestión de materias primas, composición de recetas, registro de preparaciones y consumos mediante movimientos transaccionales de inventario. El alcance de esta planificación no equivale al alcance completo del proyecto ni cierra los PB relacionados.

Se trabajará con organizaciones y datos completamente ficticios. Se reutilizarán la autenticación, las membresías, el catálogo de lectura, unidades y conversiones decimales de I1.

## Fechas y capacidad

| Referencia | Fechas | Duración / capacidad |
|---|---|---|
| Línea base aprobada | 26/11/2026–09/12/2026 | Se conserva como referencia aprobada |
| Replanificación operativa propuesta | 01/12/2026–09/12/2026 | 9 días naturales; previsión de 19 horas |
| Estado de aprobación | Pendiente del tutor principal | No presentar la propuesta como una replanificación aprobada |

I1 concluyó la verificación integrada el 30/11/2026 y se cerró el 01/12/2026, fuera de su línea base 12–25/11/2026. La propuesta operativa inicia el 01/12 para dar cabida a la revisión y coordinación restante; no altera retroactivamente las fechas aprobadas de I1. Las 19 horas son estimación de trabajo planificado, no horas efectivamente trabajadas. Se registrarán las horas reales solo cuando existan.

## Retroalimentación docente y ajuste operativo

El 30/11/2026 el profesor Horacio Daniel Kuna calificó Planificación #1 como **APROBADO CON OBS.** Consideró correctos el contenido, la definición y la configuración de I1; observó que se presentó el 29/11 aunque I1 tenía cierre previsto el 25/11, y recomendó ajustar las planificaciones siguientes cuando corresponda y reflejar los avances en la herramienta de seguimiento.

Se conservan ambas líneas base aprobadas: I1 12–25/11/2026 e I2 26/11–09/12/2026. La replanificación operativa I2 01–09/12/2026, con estimación de 19 h, sigue siendo una **propuesta para revisión**. No se afirma que el profesor aprobara esas fechas. El detalle queda en [RETROSPECTIVA_I1.md](RETROSPECTIVA_I1.md).

## Historias de usuario

### HU-I2-01 — Gestión de materias primas

Como responsable de barra, quiero gestionar las materias primas y sus cantidades de referencia para disponer de información consistente antes de formular recetas y registrar consumos.

Criterios de aceptación:

- Alta, listado, consulta individual, edición y baja lógica.
- Unidades y cantidades compatibles.
- Autorización aplicada en el servidor.
- Aislamiento de datos entre organizaciones.

### HU-I2-02 — Gestión de recetas

Como responsable de barra, quiero definir recetas y sus ingredientes para establecer las cantidades necesarias para preparar cada cóctel.

Criterios de aceptación:

- CRUD completo de recetas.
- Incorporación y modificación de ingredientes.
- Cantidades positivas y unidades compatibles.
- Cálculo decimal exacto.
- Consultar una receta no modifica existencias.

### HU-I2-03 — Registro de preparaciones y consumos

Como bartender, quiero registrar la preparación y cantidad de cócteles realizados para que el sistema descuente sus ingredientes y mantenga actualizado el inventario.

Criterios de aceptación:

- Movimientos de inventario asociados a cada preparación.
- Descuento exacto de ingredientes.
- Atomicidad transaccional.
- Prevención de duplicados.
- Rechazo de existencias insuficientes sin descuentos parciales, incluso ante dos preparaciones simultáneas que compiten por el mismo stock.
- Trazabilidad de las operaciones.

## Tareas, dependencias y estimaciones

Las estimaciones son previsiones académicas. Los enlaces llevan a las issues técnicas que desglosan criterios y evidencias.

| Tarea | Issue | Historia | PB | Dependencias | Estimación |
|---|---:|---|---|---|---:|
| T11 — Completar CRUD de materias primas | [#12](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/12) | HU-I2-01 | PB-022 | T6, T8, T9 | 3 h |
| T12 — Modelar recetas e ingredientes | [#15](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/15) | HU-I2-02 | PB-008 | T8, T11 | 2 h |
| T13 — Implementar CRUD de recetas y componentes | [#13](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/13) | HU-I2-02 | PB-027, PB-028 | T6, T11, T12 | 3 h |
| T14 — Diseñar movimientos y registrar stock inicial | [#14](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/14) | HU-I2-03 | PB-010, PB-026 | T8, T11, T12 | 2 h |
| T15 — Implementar preparaciones y consumos transaccionales | [#16](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/16) | HU-I2-03 | PB-029, PB-030 | T6, T10, T12–T14 | 4 h |
| T16 — Controlar duplicados y existencias insuficientes | [#17](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/17) | HU-I2-03 | PB-031, PB-032 | T14, T15 | 2 h |
| T17 — Verificación integrada y evidencias | [#11](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/11) | Común | PB-041, PB-042, PB-043, PB-046 | T11–T16 | 3 h |
| **Total** |  |  |  |  | **19 h** |

La matriz de dependencias expresa precedencia de trabajo; no convierte cada relación en una dependencia técnica automática. Las tareas comunes no duplican estimaciones entre historias.

## Alcance y límites

I2 cubre el incremento descrito en las tres historias. La gestión de organización y proveedores sigue dentro del alcance global aprobado y no se elimina; no forma parte de estas siete tareas ni se considera realizada por esta planificación. Se mantienen pendientes las partes integrales de cada PB que no queden cubiertas por los criterios de I2. No se incorporan otras funcionalidades de iteraciones posteriores.

## Plan de pruebas PT-I2-01 a PT-I2-11

Todas son pruebas previstas. Ninguna se considera ejecutada por estar planificada aquí. Se ejecutarán con PostgreSQL y datos ficticios; cada resultado real se registrará con fecha, commit, entorno y comando.

| ID | Escenario previsto | Comprobación |
|---|---|---|
| PT-I2-01 | CRUD de materias primas | Crear, listar, consultar, editar y dar de baja lógicamente; persistencia y conservación de historial. |
| PT-I2-02 | Unidades y cantidades de materias primas | Rechazar cantidades no positivas e incompatibilidad de magnitudes; aceptar valores representables con Decimal. |
| PT-I2-03 | CRUD de recetas e ingredientes | Crear, consultar, editar y dar de baja receta; añadir/modificar/quitar componentes válidos. |
| PT-I2-04 | Consulta sin efecto en inventario | Comparar saldos y movimientos antes/después de consultar una receta; deben permanecer iguales. |
| PT-I2-05 | Stock inicial | Registrar saldo inicial ficticio y verificar movimiento persistido, unidad base y saldo resultante. |
| PT-I2-06 | Preparación válida y consumos sucesivos | Registrar cóctel y cantidad; verificar movimientos y descuento exacto para cada ingrediente. Repetir consumos sucesivos y comprobar con valores Decimal persistidos que no aparece pérdida acumulativa de precisión ni redondeo entre operaciones. Trazabilidad: HU-I2-03 (descuento exacto y trazabilidad de operaciones), PB-029/PB-030. |
| PT-I2-07 | Atomicidad ante error | Forzar un fallo dentro del circuito y comprobar rollback de preparación, movimientos y saldo. |
| PT-I2-08 | Solicitud duplicada | Repetir la misma clave/solicitud; confirmar que no se duplica preparación ni consumo. |
| PT-I2-09 | Stock insuficiente y aislamiento | Denegar sin descuentos parciales; verificar autorización de servidor y que una organización no consulta ni altera datos de otra. |
| PT-I2-10 | Regresión e integración | Ejecutar la suite completa sobre PostgreSQL, incluyendo I1, y revisar migraciones, configuración y evidencias reproducibles; incluir la regresión del caso de consumos sucesivos de PT-I2-06 para preservar la precisión Decimal/NUMERIC tras cada persistencia. |
| PT-I2-11 | Concurrencia por las últimas existencias | Con PostgreSQL y dos conexiones independientes, lanzar simultáneamente dos solicitudes distintas de 50 ml sobre un saldo de 50 ml. Solo una preparación debe confirmarse; la otra debe rechazarse por stock insuficiente. Saldo final 0 ml, una preparación y sus movimientos persistidos, sin saldo negativo ni descuentos parciales. Trazabilidad: HU-I2-03, T15–T17, PB-029–032. |

## Definition of Done de I2

- Criterios de aceptación de las historias cubiertos por código y pruebas automatizadas; todo criterio no cubierto queda marcado explícitamente como pendiente.
- CRUD de materias primas y recetas validado en PostgreSQL; bajas lógicas conservan referencias e historial.
- Cantidades se validan con Decimal/NUMERIC y unidades dimensionalmente compatibles; consultas de solo lectura no mutan inventario.
- Preparaciones y movimientos se escriben atómicamente; duplicados e insuficiencia de stock no generan descuentos parciales, incluso bajo concurrencia (PT-I2-11).
- Autorización y aislamiento multiorganización probados en servidor.
- Migraciones, comprobaciones del framework y suite completa ejecutadas; entorno/versiones/comandos/resultados documentados.
- Se actualizan ER, trazabilidad y README.
- Evidencias solo con datos ficticios; sin contraseñas ni secretos en el repositorio.
- Issues permanecen abiertas hasta revisión y aceptación del estudiante; no se declaran completos los PB integrales por cubrir un subconjunto.
- Se registran desviaciones y horas reales únicamente cuando se observen; la planificación propuesta espera validación del tutor.

## Riesgos y respuestas

| Riesgo | Seguimiento / respuesta |
|---|---|
| Desviación temporal de I1 y propuesta comprimida de 9 días | Revisar avance diariamente, registrar bloqueos y reestimar con el tutor sin alterar la línea base aprobada. |
| Complejidad de saldos, concurrencia y rollback | Priorizar un circuito mínimo trazable; probar transacciones y escenarios concurrentes antes de aceptar. |
| Redondeo/escala decimal y compatibilidad dimensional | Reutilizar servicio I1, validar antes de persistir y añadir casos límite. |
| Bajas lógicas y referencias históricas | Definir restricciones y validar que recetas/movimientos conservan el contexto. |
| Requisitos globales fuera de I2 | Mantener explícitamente organización/proveedores y demás CRUD aprobados en el alcance global y en su planificación correspondiente. |
| Diferencia de entorno | I1 fue verificada en PostgreSQL 16.2 mediante pgserver y en Docker Compose/PostgreSQL 17.12 mediante GitHub Actions el 01/12/2026. Repetir la verificación en el entorno objetivo para I2. |

## Seguimiento diario propuesto

Al inicio de cada jornada, revisar tareas desbloqueadas y dependencias; al final, reflejar en GitHub Projects el estado respaldado por evidencia, registrar incidencias y bloqueos y anotar horas únicamente si se trabajaron efectivamente. Mantener visible la línea base y registrar cualquier desviación/propuesta con fecha e impacto, sin atribuir aprobación. I1 se cerró el 01/12/2026. En I2, cuando una tarea tenga resultados y evidencias pero aún requiera aceptación, usar In Review (o estado equivalente) y conservar abierta la issue hasta su revisión. Sin actividad observada no se anotan horas ni progreso.

## Trazabilidad en GitHub

- [Product Backlog aprobado — 48 elementos](https://github.com/users/agustinleoarriola/projects/1/views/1)
- [Sprint 2 · Planificación](https://github.com/users/agustinleoarriola/projects/1/views/4)
- Historias HU-I2-01–HU-I2-03: tarjetas del Project.
- Tareas técnicas T11–T17: issues [#11](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/11), [#12](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/12), [#13](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/13), [#14](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/14), [#15](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/15), [#16](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/16), [#17](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/17).
- [Matriz de trazabilidad y validación I2](TRAZABILIDAD_Y_CALIDAD_I2.md).

## Registro de ejecución — 02/12/2026

T11 fue aceptada funcionalmente por el estudiante tras la revisión técnica independiente comunicada sobre `028aefa`. La PR #18 se integró en `main` mediante el merge commit `1b5338017eea19b6ac4efbbbe5915abae55ce297`; issue #12 cerrada y HU-I2-01/T11 figuran en Done. Tras el merge, una ejecución local aplicó 22 migraciones y superó 43/43 pruebas sobre PostgreSQL 16.2 (pgserver 0.1.4), `check` sin incidencias y sin cambios de migración. GitHub Actions verificó ese mismo merge commit en PostgreSQL 17.12 con 43/43 pruebas y comprobaciones limpias (run [46906860820](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46906860820)).

T12 comenzó en la rama independiente `feat/t12-recipe-model`, basada en `main`; issue #15 y HU-I2-02 figuran en In Progress. La línea base y la propuesta temporal, así como la estimación aprobada de 2 h para T12, no se modifican. El trabajo se limita al modelo de receta/ingrediente, sus restricciones, migración, pruebas y documentación; T13–T16 no se iniciaron. Los resultados detallados de la rama y sus límites se registran en [RESULTADOS_T12.md](RESULTADOS_T12.md). La issue #15 permanece abierta para revisión técnica.

