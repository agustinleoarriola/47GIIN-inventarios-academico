# Matriz de trazabilidad y estrategia de validación — Iteración 1

**Estado:** PT-I1-01 a PT-I1-09 superadas; suite integrada de 29 pruebas y flujo HTTP real verificados en T7 sobre PostgreSQL 16.2. Catálogo de solo lectura; CRUD integral y aceptación final siguen pendientes. Docker Compose/PostgreSQL 17.12 se verificó el 01/12/2026. Se conserva el Product Backlog original.

## Objetivos e historias seleccionadas

| HU del Sprint | Referencias PB | Tareas (issues) | Necesidad | Validación prevista |
|---|---|---|---|---|
| **HU-I1-01** | PB-020; apoyo PB-002, PB-003, PB-004, PB-005, PB-019, PB-017 | #1, #2, #3, #4, #5, #6, #7 | Acceso a funcionalidades según rol | PT-I1-01 a PT-I1-05, revisión de permisos y evidencias de servidor |
| **HU-I1-02** | PB-007, PB-022, PB-024; apoyo PB-005, PB-017, PB-019 | #1, #3, #4, #5, #7, #8, #9, #10 | Consulta de materia prima ficticia y equivalencia comercial/base | PT-I1-06 a PT-I1-09, consulta a PostgreSQL y revisión de precisión decimal |

No se considera el diseño parcial de PB-002, PB-004, PB-005, PB-007, PB-017 ni PB-022 una finalización del requisito integral.

## Criterios y pruebas previstas

| Historia | Criterio a comprobar | Prueba | Esperado | Observado | Estado | Evidencia |
|---|---|---|---|---|---|---|
| HU-I1-01 | Login correcto | PT-I1-01 | Sesión autorizada | Redirección HTTP 302 y pantalla protegida HTTP 200 | Superada | `apps/access/tests.py` |
| HU-I1-01 | Login incorrecto | PT-I1-02 | Rechazo | HTTP 200 con sesión no autenticada | Superada | `apps/access/tests.py` |
| HU-I1-01 | Acceso denegado por rol | PT-I1-03 | Denegación desde servidor | Bartender recibe HTTP 403 | Superada | `apps/access/tests.py` |
| HU-I1-01 | Acceso permitido por rol | PT-I1-04 | Acceso según política ficticia | Responsable y Administración reciben HTTP 200 | Superada | `apps/access/tests.py` |
| HU-I1-01 | Acceso anónimo | PT-I1-05 | No se expone contenido | Redirección HTTP 302 a login; no se muestra pantalla | Superada | `apps/access/tests.py` |
| HU-I1-02 | Persistencia y lectura del catálogo | PT-I1-06 | Materias primas ficticias recuperadas desde PostgreSQL, equivalencias visibles y aislamiento por organización | Dos registros persistidos y presentados: 0,7 L = 700 ml; 0,05 L = 50 ml; acceso y aislamiento comprobados | Superada en T9 | `apps/catalog/tests.py`, `docs/RESULTADOS_T9.md` |
| HU-I1-02 | Conversión comercial a base | PT-I1-07 | 0,7 L = 700 ml | 0.700000 L → 700.000000 ml | Superada | `apps/units/tests.py`, `docs/RESULTADOS_T10.md` |
| HU-I1-02 | Conversión comercial a base | PT-I1-08 | 0,05 L = 50 ml | 0.050000 L → 50.000000 ml | Superada | `apps/units/tests.py`, `docs/RESULTADOS_T10.md` |
| HU-I1-02 | Persistencia precisa | PT-I1-09 | NUMERIC recupera el valor exacto | Cantidad y factor recuperados como Decimal; PostgreSQL informa `numeric` | Superada | `apps/units/tests.py`, `docs/RESULTADOS_T10.md` |

**Al ejecutar una prueba:** reemplazar «—» con el valor realmente observado; registrar fecha, commit, comando/pasos y archivo o URL de evidencia. Marcar satisfecha/fallida, y abrir una incidencia si procede. Conservar historial de cambios y no sustituir silenciosamente una evidencia fallida.

## Verificación de artefactos de diseño (no son pruebas de ejecución)
- #1 (PB-002): revisión de trazabilidad de requisitos hacia HU, tareas y criterios; **pendiente**.
- #2 (PB-003): revisión de la matriz mínima de roles, con accesos permitidos y denegados; **pendiente**.
- #3 (PB-004): revisión de componentes e interfaces del submodelo inicial; **pendiente**.
- #4 (PB-005): revisión de relaciones, claves y restricciones; el modelo completo en 3FN será otro hito; **pendiente**.
- #8 (PB-007): revisión de unidades base y reglas, con ejemplos de conversión; **pendiente**.

## Trazabilidad a nivel de cambios
Registrar por cada tarea: `PB → HU → GitHub issue → commit (refs #N) → caso PT → resultado → evidencia → informe de cierre`.

## Incidencias y desviaciones
PT-I1-01 a PT-I1-09 están ejecutadas; PT-I1-06 se superó en T9. Si aparecen incidencias nuevas, registrar fecha, trabajo planificado, trabajo real, motivo, impacto, acción correctiva y referencia al issue. No inventar horas efectivas ni resultados.


## Refuerzo de precisión de entrada

La revisión independiente del tutor el 30/11 detectó que una escritura ORM directa de `Decimal("0.7000009")` en `NUMERIC(24,6)` se redondeaba a `0.700001`. T10 añadió `ExactDecimalField` para validar antes de la persistencia ORM; la suite integrada comprueba el rechazo en creación, actualización y `bulk_create`, además de las cantidades de presentación de T9. La escritura SQL directa no está cubierta por ese control de aplicación.

**Suite integrada posterior a T9:** 29 pruebas superadas en PostgreSQL 16.2 mediante pgserver 0.1.4: 8 de acceso, 11 de unidades/precisión y 10 de catálogo/autorización. `check` sin incidencias y `makemigrations --check --dry-run` sin cambios. La diferencia con PostgreSQL 17.12 de Docker Compose permanece como validación pendiente.


## Integración y cierre de verificación T7 (30/11/2026)

La ejecución integrada repitió las 29 pruebas de `apps.access`, `apps.units` y `apps.catalog` sobre una base temporal PostgreSQL nueva, aplicó 22 migraciones, pasó `manage.py check` y `makemigrations --check --dry-run), y comprobó por HTTP el login, la consulta del catálogo, las dos equivalencias, el aislamiento por organización, el rechazo al Bartender y el logout. Los resultados detallados están en [RESULTADOS_T7.md](RESULTADOS_T7.md). La prueba independiente del tutor T9 (29 pruebas) se conserva separada en [RESULTADOS_T9.md](RESULTADOS_T9.md).

Las issues #1–#10 continúan abiertas para aceptación del estudiante. La línea base I1 aprobada fue 12–25/11/2026; las verificaciones registradas el 30/11 no se atribuyen a ese intervalo. El Product Backlog, historias y estimaciones permanecen sin cambios.

## Actualización del seguimiento — 01/12/2026

Las revisiones documentales de #1, #2, #3, #4 y #8 se completaron dentro del alcance I1. La [ejecución CI #1](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46703802378) reprodujo PT-I1-01 a PT-I1-09 y la suite de 29 pruebas en PostgreSQL 17.12 mediante Docker Compose. Con el cierre técnico de T5 (véase [RESULTADOS_T5.md](RESULTADOS_T5.md)), las diez issues figuran en Done y sus 28 criterios de tarea están verificados. La aceptación final del incremento sigue pendiente; no se cierran los ítems integrales PB.


## Aceptación y cierre de I1 — 01/12/2026

Tras revisar los diez criterios de las dos historias y la [validación funcional final](VALIDACION_FUNCIONAL_FINAL_I1_2026-12-01.md), se confirmó la aceptación del incremento y se actualizaron las dos tarjetas a Done. La vista Sprint 1 se recargó y verificó: 2 historias y 10 tareas técnicas en Done, 28/28 criterios de tarea y 10/10 criterios de historia verificados, 29/29 pruebas superadas y 30 h de estimación original. La ejecución CI en PostgreSQL 17.12 complementa la comprobación funcional en PostgreSQL 16.2. No se dispone de capturas visuales de la aplicación; no se atribuye aprobación docente ni validación operativa por Paradiso Valencia. Se conserva la desviación de seis días naturales respecto del fin previsto (25/11), sin modificar Product Backlog, estimaciones ni I2.


## T11 — PB-022 / HU-I2-01 — 02/12/2026

`apps.catalog` amplía el catálogo de lectura con mantenimiento acotado de materias primas y presentaciones. Responsable de barra puede crear, editar y dar de baja lógicamente; Administración conserva solo lectura y Bartender permanece denegado. La pertenencia de objetos se resuelve en servidor por membresía/organización activa. Los formularios validan unicidad, compatibilidad dimensional y Decimal con escala representable; la unidad base no cambia en edición. Las bajas conservan filas y presentaciones relacionadas.

En PostgreSQL 16.2 local, la suite completa tuvo 39/39 pruebas superadas (29 de regresión I1 y 10 nuevas de catálogo T11); se aplicaron 22 migraciones, `check` no detectó incidencias y `makemigrations --check --dry-run` no encontró cambios. Detalle y límites: [RESULTADOS_T11.md](RESULTADOS_T11.md). GitHub Actions verificó este cambio en PostgreSQL 17.12 mediante Docker Compose, con 39/39 pruebas superadas (run 46900160289); no se atribuye aceptación al tutor ni al estudiante. Issue #12 permanece abierta.


## Revisión independiente y correcciones adicionales de T11 — 02/12/2026

El tutor principal comunicó una verificación independiente del commit `69ba2d7` sobre una base PostgreSQL 16.2 nueva: 39/39 pruebas superadas, sin incidencias de Django y sin migraciones pendientes. En esa revisión reprodujo dos defectos posteriores a los casos probados: se podía escoger L como unidad base aunque `is_base=False`, y una presentación de `999999999999999999` L superaba el rango de la equivalencia a ml y causaba HTTP 500 en detalle/listado. La revisión independiente y la ejecución previa no se atribuyen a ChatGPT Work.

Las correcciones de esta sesión están en commits [`34a98d7`](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/34a98d714870678d15416f694262bdbc4865c2f8) y [`ae21681`](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/ae21681ee7c3d9f6e15bc05d5a6699220d6bea09), ambos `refs #12`. `RawMaterial` rechaza en el modelo unidades no canónicas; el formulario restringe y explica la opción. `CommercialPresentation` reutiliza `convert_quantity` durante `clean()` para validar la equivalencia antes de guardar; errores de precisión/rango son errores de validación. Altas y ediciones inválidas no persisten. Catálogo y detalle muestran un aviso y HTTP 200 para filas antiguas no convertibles, sin modificar esos registros.

En PostgreSQL 16.2 local, 43/43 pruebas superadas: 29 regresiones I1 y 14 casos de catálogo T11; `migrate` aplicó 22 migraciones, `check` sin incidencias y `makemigrations --check --dry-run` sin cambios. GitHub Actions [run 46903506528](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46903506528) sobre `ae21681` finalizó correctamente en PostgreSQL 17.12 con 43/43 pruebas. Issue #12 sigue abierta y las correcciones requieren una nueva revisión independiente y aceptación personal.


## Confirmación técnica independiente de T11 — commit 028aefa

El revisor comunicó que validó independientemente el commit `028aefa` en PostgreSQL 16.2 sobre una base nueva: 43/43 pruebas, 22 migraciones aplicadas, Django `check` sin incidencias y ninguna migración pendiente. Confirmó el rechazo de las conversiones no representables durante alta y edición, que las ediciones inválidas conservan los valores originales y que catálogo/detalle responden HTTP 200 con registros heredados problemáticos. Los resultados son atribuidos al revisor y no a ChatGPT Work. La issue #12 permanece abierta y HU-I2-01 sigue In Progress hasta la aceptación funcional expresa del estudiante.
