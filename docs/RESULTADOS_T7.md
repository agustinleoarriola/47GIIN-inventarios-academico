# T7 (PB-017) — verificación e integración final de I1

**Actualización del 01/12/2026:** las limitaciones de entorno, capturas y aceptación descritas para las ejecuciones anteriores corresponden al momento de esas comprobaciones. Posteriormente se verificó [Docker Compose/PostgreSQL 17.12 y la suite de I1](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46703802378), se cerró I1 con sus dos historias y diez tareas en Done y se obtuvieron [ocho capturas funcionales](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46711280497). Los resultados históricos se conservan; este cierre no equivale a aprobación docente ni cierre del PB integral.

**Fecha real de verificación:** 30/11/2026.  
**Issue:** [#7 — pruebas y evidencias I1](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/7).  
**Commit de código verificado:** [`db207658cc26b853cc082fe65b83b2867db168e5`](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/db207658cc26b853cc082fe65b83b2867db168e5). Es una corrección de fixtures para quitar contraseñas fijas de prueba; la implementación integrada de T5/T6/T8/T9/T10 está en los commits anteriores enlazados en este documento y sus resultados.  
**Estado actual (01/12/2026):** T7 cerrada técnicamente; la aceptación final del incremento sigue pendiente. Los resultados del 30/11 se conservan como registro histórico.

## Entorno y método

- Python 3.12.14, Django 5.2.19, Psycopg 3.3.9 y pgserver 0.1.4 con PostgreSQL 16.2.
- Entorno virtual de Python con dependencias fijadas en `requirements.txt`; `pip install -r requirements.txt` confirmó las versiones requeridas y `pip check` no detectó dependencias rotas.
- La base se inicializó en un directorio `PGDATA` nuevo. PostgreSQL escuchó únicamente en `127.0.0.1` por TCP porque el entorno impide sockets Unix. No se usó SQLite.
- Las migraciones y la suite de pruebas se ejecutaron sobre PostgreSQL real. La base temporal de pruebas se creó desde cero por el runner.
- No se registran horas efectivamente trabajadas. Las estimaciones de las tareas siguen siendo previsiones académicas.

## Comandos y resultados observados

```text
python -m pip install -r requirements.txt
Dependencias fijadas ya satisfechas en el entorno virtual.

python -m pip check
No broken requirements found.

python manage.py makemigrations --check --dry-run
No changes detected.

python manage.py migrate --noinput
Migraciones aplicadas en el clúster/base nueva; 22 registros en django_migrations.

python manage.py check
System check identified no issues (0 silenced).

python manage.py seed_i1_demo   # ejecutado dos veces
Ambas ejecuciones finalizaron; la segunda no cambió contraseñas.

python manage.py seed_i1_catalog   # ejecutado dos veces
Ambas ejecuciones finalizaron; se conservaron los dos registros ficticios.

python manage.py test apps.access apps.units apps.catalog -v 2
Found 29 test(s).
Ran 29 tests; OK.
```

Los comandos de seed no publican credenciales aquí: las cuentas se generaron en la base local y sus contraseñas temporales no se incorporaron al repositorio. Los tests ya no incluyen valores de contraseña fijos; usan `force_login()` para los casos autenticados.

Se inició Django con `python manage.py runserver 127.0.0.1:8765 --noreload`. El endpoint `/accounts/login/` respondió HTTP 200. Con peticiones HTTP reales del servidor se observaron estos resultados:

| Flujo | Resultado real |
|---|---|
| Login válido de Responsable | HTTP 302 a `/acceso/prueba/`; la pantalla autorizada quedó disponible. |
| Consulta del catálogo | HTTP 200; aparecen las dos muestras y sus equivalencias. |
| Aislamiento de organización | La respuesta no incluyó el registro ficticio creado para otra organización. |
| Logout | POST HTTP 302 a `/accounts/login/`; una nueva petición a la pantalla protegida volvió a redirigirse al login. |
| Usuario anónimo | Consulta de catálogo HTTP 302 al login. |
| Bartender | Login HTTP 302; consulta directa de catálogo HTTP 403. |

Los resultados de autorización, precisión, dimensiones y membresías inactivas se corroboraron también en la suite automatizada. Una consulta directa a PostgreSQL confirmó `pg_typeof(package_quantity) = numeric`; los valores recuperados fueron `0.700000 L` y `0.050000 L`. La suite verifica que el servicio produce exactamente `700.000000 ml` y `50.000000 ml`.

## Resultados PT-I1-01 a PT-I1-09

| Prueba | Resultado observado | Evidencia |
|---|---|---|
| PT-I1-01 — Login válido | Superada: sesión y redirección HTTP 302; pantalla protegida HTTP 200. | `apps/access/tests.py`; flujo HTTP del servidor. |
| PT-I1-02 — Credenciales inválidas | Superada: formulario muestra error y no crea sesión autenticada. | `apps/access/tests.py`. |
| PT-I1-03 — Bartender restringido | Superada: HTTP 403 en servidor; catálogo también responde 403. | `apps/access/tests.py`; flujo HTTP del servidor. |
| PT-I1-04 — Responsable/Administración | Superada: permisos de consulta concedidos a ambos perfiles. | `apps/access/tests.py`, `apps/catalog/tests.py`. |
| PT-I1-05 — Usuario anónimo | Superada: HTTP 302 al login para rutas protegidas. | `apps/access/tests.py`; flujo HTTP del servidor. |
| PT-I1-06 — Consulta persistida | Superada: dos materias primas y presentaciones ficticias recuperadas de PostgreSQL; ambas se renderizan. | `apps/catalog/tests.py`; petición HTTP. |
| PT-I1-07 — 0,7 L | Superada: `0.700000 L → 700.000000 ml`, exacto. | `apps/units/tests.py`, `apps/catalog/tests.py`. |
| PT-I1-08 — 0,05 L | Superada: `0.050000 L → 50.000000 ml`, exacto. | `apps/units/tests.py`, `apps/catalog/tests.py`. |
| PT-I1-09 — Persistencia NUMERIC | Superada: valores recuperados como `Decimal`; PostgreSQL informa `numeric`. | `apps/units/tests.py`; consulta SQL sobre `catalog_commercialpresentation`. |

La suite completa fue de 29 pruebas: 8 de acceso, 11 de unidades y precisión, y 10 de catálogo. Incluye rechazo de dimensiones incompatibles, escalas no representables, factores inválidos, membresías/organizaciones inactivas y duplicidad de unidad base.

## Verificación independiente de T9

El 30/11/2026 se revisó T9 y se ejecutó independientemente **29/29 pruebas** en una base de pruebas nueva PostgreSQL 16.2: 8 de acceso, 11 de unidades/precisión y 10 de catálogo; 22 migraciones aplicadas; `manage.py check` con 0 incidencias; `makemigrations --check --dry-run` sin cambios; y confirmación del rechazo de valores con escala excesiva en las tres vías ORM probadas. 

En `RESULTADOS_T9.md` se conserva por separado la ejecución histórica anterior de 28 pruebas; este resultado independiente posterior de 29 no la reemplaza ni se atribuye a la misma ejecución.

## Revisión de la Definition of Done de `SPRINT_1.md`

| Criterio DoD | Estado al 30/11/2026 | Límite o evidencia |
|---|---|---|
| Instalación reproducible, configuración sin secretos y migraciones PostgreSQL | **Parcialmente verificado** | Dependencias fijadas, `.env.example`, migraciones en PostgreSQL 16.2 nuevo y comprobación del esquema. No se ejecutó Docker Compose/PostgreSQL 17.12; no se dispuso de escáner especializado de secretos. |
| Acceso protegido por perfil y autorización en servidor | **Verificado para el alcance I1** | Login, responsable/administración permitidos, Bartender denegado, anónimo redirigido y membresías/organizaciones inactivas denegadas. |
| Catálogo de prueba consultable bajo autorización | **Verificado parcialmente** | Listado de solo lectura, dos registros ficticios y aislamiento por organización. El CRUD integral PB-022 sigue pendiente. |
| Conversiones exactas y persistencia NUMERIC | **Verificado para los dos ejemplos I1** | `0,7 L = 700 ml`, `0,05 L = 50 ml`; tipo PostgreSQL `numeric`; validación previa ORM de escala. SQL directo puede omitir la validación de aplicación. |
| Pruebas ejecutadas, resultados documentados e incidencias registradas | **Verificado** | PT-I1-01 a PT-I1-09 y suite 29/29 documentadas; hallazgo de redondeo registrado y corregido. Capturas gráficas no generadas por falta de un navegador Chromium funcional. |
| Issues se actualizan solo con evidencia real | **Verificado como procedimiento** | Las issues #1–#10 permanecen abiertas a la espera de revisión/aceptación; no se marcaron como completadas. |

## Seguimiento de T1–T10

| Tarea / issue | Diseño documentado | Implementación | Verificación ejecutada | Aceptación | Limitación residual |
|---|---|---|---|---|---|
| T1 / #1 — PB-002 | Sí, requisitos y criterios I1. | Especificación, sin código de negocio. | Revisión documental; no es prueba de software. | Pendiente del estudiante. | El requisito integral PB-002 supera I1. |
| T2 / #2 — PB-003 | Sí, perfiles y matriz de permisos. | Perfiles en `OrganizationMembership`; políticas de T6. | Pruebas de acceso por perfil. | Pendiente del estudiante. | Matriz completa de todas las funciones pendiente. |
| T3 / #3 — PB-004 | Sí, arquitectura modular. | Apps Django parciales access/units/catalog. | `check`, migraciones, pruebas integradas. | Pendiente del estudiante. | Arquitectura del producto completo pendiente. |
| T4 / #4 — PB-005 | Sí, submodelo ER. | Organización/membresía, unidad, materia prima y presentación parciales. | Relaciones y migraciones verificadas. | Pendiente del estudiante. | Modelo completo y 3FN global siguen pendientes. |
| T5 / #5 — PB-019 | Sí, instalación y configuración. | Django/PostgreSQL, dependencias fijadas y entorno. | Verificación independiente T5 previa; en esta sesión migraciones limpias en PG16.2. | Pendiente del estudiante. | Docker Compose/PG17.12 y escaneo especializado pendientes. |
| T6 / #6 — PB-020 | Sí, requisitos, perfiles y autorización. | Login/logout, organizaciones, membresías y pantalla protegida. | 8 pruebas de acceso en suite; HTTP real. | Pendiente del estudiante. | No se amplió a todas las funciones de la aplicación. |
| T7 / #7 — PB-017 | Sí, PT-I1-01 a PT-I1-09. | Integración y documentación de evidencias. | 29 pruebas; servidor y flujos HTTP reales. | Pendiente del estudiante. | Capturas gráficas no disponibles en este entorno. |
| T8 / #8 — PB-007 | Sí, unidades, magnitudes y factores. | Catálogo parcial de unidades y servicio decimal. | Pruebas de conversión y persistencia. | Pendiente del estudiante. | PB-007 integral permanece abierto. |
| T9 / #9 — PB-022 | Sí, consulta parcial y reglas de equivalencia. | Modelos, migración, seed idempotente, vista de lectura. | PT-I1-06, roles, aislamiento y suite integrada. | Pendiente del estudiante. | CRUD completo PB-022 pendiente. |
| T10 / #10 — PB-024 | Sí, precisión y escala. | `Decimal`, `NUMERIC`, `ExactDecimalField` y conversión. | PT-I1-07/08/09; rechazos de escala en rutas ORM. | Pendiente del estudiante. | SQL directo puede omitir la validación previa; escala del sistema completo por definir. |

## Desviaciones, incidencias y riesgos residuales

- La línea base aprobada sitúa I1 entre el **12 y el 25/11/2026**. Las verificaciones de esta consolidación son del **30/11/2026**, cinco días naturales después del fin previsto. No se atribuye el trabajo al intervalo aprobado ni se da por aprobada una replanificación. No se retrodató trabajo y no se inventan horas efectivas.
- Una comprobación independiente anterior detectó que guardar `Decimal("0.7000009")` directamente podía redondearse a `Decimal("0.700001")` en `NUMERIC(24,6)`. Se reforzó el campo decimal y se probaron `objects.create()`, `QuerySet.update()` y `bulk_create()`. Las rutas SQL directas no quedan interceptadas por la validación ORM.
- El entorno no dispone de Docker/Docker Compose ni de herramientas `gitleaks`, `trivy` o `detect-secrets`. Por eso no se acredita la imagen PostgreSQL 17.12 ni un escaneo especializado. La revisión heurística del repositorio sí detectó tres contraseñas de prueba fijas en fixtures; se retiraron y la suite volvió a pasar. No se hallaron claves privadas, tokens GitHub ni claves AWS.
- Se intentó capturar pantallas, pero `/usr/bin/chromium` es un wrapper sin el binario `/usr/lib/chromium/chromium`. No se generaron ni se adjuntan capturas. El flujo se verificó por HTTP real sin navegador gráfico.
- Este incremento no satisface el alcance íntegro del proyecto: no incorpora el CRUD de PB-022, el modelo global 3FN ni funcionalidades de I2. El documento docente «Requisitos del proyecto a desarrollar» mantiene requisitos de arquitectura, modelo completo, aproximadamente 15 operaciones CRUD para el producto, y un mínimo de tres operaciones CRUD dentro del 20% programable; esta I1 es un incremento parcial y no se declara cumplimiento de esos requisitos globales.

## Fuentes del proyecto

- [Sprint 1 y Definition of Done](SPRINT_1.md).
- [Resultados T5](RESULTADOS_T5.md), [T6](RESULTADOS_T6.md), [T8](RESULTADOS_T8.md), [T9](RESULTADOS_T9.md) y [T10](RESULTADOS_T10.md).
- [Plan de pruebas I1](PRUEBAS_I1.md) y [matriz de trazabilidad](TRAZABILIDAD_Y_CALIDAD_I1.md).
- Google Drive, «Requisitos del proyecto a desarrollar», apartados «Cuestiones generales», «Con respecto a la programación del 20% del proyecto» y «Entregables a presentar» (consultado el 30/11/2026).

## Consolidación técnica — 01/12/2026

La [ejecución CI #1](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46703802378) confirmó PostgreSQL 17.12 en Docker Compose, instalación limpia, 22 migraciones, 29/29 pruebas, `check` correcto, ausencia de cambios de migración y HTTP 200 en login. El escaneo especializado y la ejecución local adicional quedan detallados en [RESULTADOS_T5.md](RESULTADOS_T5.md). Se completó la DoD técnica de I1 dentro de su alcance (catálogo de solo lectura y dos equivalencias); las diez issues están cerradas, 28/28 criterios verificados. Las historias siguen pendientes de aceptación final. No cambia la fecha real del trabajo ni se amplía I1 al alcance integral del PB.
