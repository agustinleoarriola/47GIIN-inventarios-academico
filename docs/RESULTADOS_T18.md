# Resultados T18 — gestión de datos generales de organización

**Issue:** [#25 — PB-021](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/25)  
**Historia:** HU-I3-01. **Estimación aprobada:** 3 h (previsión, no tiempo trabajado).  
**Inicio efectivo registrado:** 09/12/2026, después de integrar la planificación mediante PR #36.  
**Línea base conservada:** 10–23/12/2026. El inicio efectivo del trabajo se registra con su fecha real; no modifica la línea base.  
**Rama:** `feature/t18-organization-crud`.  
**Estado:** implementación en curso, con verificación automatizada satisfactoria en Actions; pendiente de revisión y aceptación independiente. Issue abierta, estado de Projects In Progress. No se declara T18 Done.

## Alcance implementado

- Reutiliza `Organization` de I1. El código técnico permanece estable y el nombre visible es editable.
- Ofrece listado y detalle limitados a organizaciones activas con membresía activa del usuario.
- Responsable y Administración pueden consultar su organización; solo Administración con membresía activa en esa misma organización puede editar el nombre o desactivarla.
- El alta requiere el permiso global Django `access.create_organization` (capacidad funcional `organization.create`). Una membresía o perfil no lo concede. El alta no genera membresías ni perfiles.
- La baja es lógica (`is_active=False`). La interfaz, el modelo y el QuerySet impiden el borrado ordinario; se conservan claves y registros históricos.
- Las URL y POST de organizaciones ajenas quedan fuera del queryset autorizado.

La tarea no implementa CRUD de proveedores, datos de reposición, alta/asignación de membresías, ni el resto de I3. Las verificaciones de conservación se limitan a membresía, materia prima, receta, ingrediente y movimiento de inventario; no se atribuye cobertura de T19–T28.

## Criterios y estado de verificación

| Criterio | Implementación | Evidencia automatizada | Estado |
|---|---|---|---|
| Reutilizar Organization y mantener identificador técnico | Modelo existente; edición solo del nombre visible | Prueba de estabilidad del código y relaciones | Verificado en suite Actions |
| Listar y consultar solo organizaciones autorizadas | Membresía activa, organización activa, perfiles Responsable/Administración | Pruebas de listado/detalle y aislamiento | Verificado en suite Actions |
| Editar/desactivar solo como Administración de esa organización | Comprobación en servidor y POST | Pruebas Responsable denegado, Admin permitido y membresía inactiva denegada | Verificado en suite Actions |
| Alta mediante autorización global explícita | Permiso de modelo `access.create_organization` | Prueba de denegación sin permiso y alta sin membresía automática | Verificado en suite Actions |
| No crear acceso automáticamente | Sin escritura en OrganizationMembership en alta | Aserciones de membresías ausentes | Verificado en suite Actions |
| No borrar físicamente; conservar referencias | Métodos delete de instancia/QuerySet bloqueados; desactivación lógica | Pruebas de referencias a membership, catálogo, receta e inventario | Verificado en suite Actions |
| Compatibilidad de I1/I2 | Migración de permiso; datos y relaciones existentes sin alteración | Migraciones y suite completa sobre base temporal nueva | Verificado en suite Actions; instalaciones existentes no alteradas |

## Comprobaciones de la implementación original (09/12/2026)

Entorno de trabajo: Python 3.12.14 en `.venv`; Django 5.2.19; psycopg 3.3.9. Docker y `psql` no están instalados. Se instaló pgserver 0.1.4, pero el entorno restringe la creación de sockets Unix requerida por el servidor, por lo que no se pudo iniciar PostgreSQL.

| Comprobación | Resultado real |
|---|---|
| `python manage.py check` | 0 incidencias. |
| `python manage.py makemigrations --check --dry-run` | Sin cambios de migración pendientes; Django avisó que no pudo comprobar el historial aplicado porque no había servidor PostgreSQL. |
| `python -m compileall -q apps config` | Correcto. |
| `python manage.py test --verbosity 1` local | Django descubrió 122 pruebas (115 previas + 7 nuevas), pero no llegó a ejecutarlas: conexión PostgreSQL rechazada en `127.0.0.1:5432` al crear la base de pruebas. |
| GitHub Actions — PostgreSQL 17.12 | [Run 48405410903](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48405410903), commit `cd6a0c21e6ea9f618e92d1a702ddb106c57194ee`: workflow completo satisfactorio; pasos de instalación, configuración, migraciones, Django check, verificación de migraciones, suite de pruebas, arranque y HTTP login terminaron correctamente. La ejecución cubre las 122 pruebas descubiertas. |
| Capturas visuales I1 | [Run 48405410841](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48405410841): satisfactorio; valida los flujos visuales previos de I1 y no constituye una prueba específica de la UI de organización de T18. |

Comandos reproducibles usados (requieren PostgreSQL accesible):

~~~sh
python manage.py migrate --noinput
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test --verbosity 2
~~~

**Commit de implementación:** [`cd6a0c2`](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/cd6a0c21e6ea9f618e92d1a702ddb106c57194ee).  
**Pull Request:** [#38 — T18 gestión de organización](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/pull/38), abierta para revisión técnica.  
**Resultados de Actions:** ejecución verificada arriba. La aceptación personal/técnica y el cierre de T18 siguen pendientes.

## Límites de protección

Las vistas restringen consultas y escrituras ordinarias en el servidor. `Organization.code` no puede cambiarse mediante `save()`, `QuerySet.update()` ni `bulk_update()` ordinarios; borrar físicamente tampoco está permitido por las operaciones ORM habituales. No se afirma protección frente a SQL directo, `bulk_create`, acceso administrativo privilegiado u otras vías que eviten estos métodos de Python.

## Revisión correctiva previa a la aceptación (09/12/2026)

El 09/12/2026 se incorporaron regresiones a raíz de la revisión independiente de la PR #38:

- El alta requiere una asignación directa e individual de `access.create_organization` en `user_permissions`. La pertenencia a una organización, el perfil Administración, un grupo con ese permiso y el estado de superusuario por sí solos no autorizan la acción. La interfaz oculta el enlace y la ruta deniega GET/POST sin la asignación directa.
- Se verifica la estabilidad de `Organization.code` en `save()`, `QuerySet.update()` y `bulk_update()`; la prueba confirma que el valor persistido no cambia.
- Se agregaron casos de aislamiento para Administración de otra organización, GET y POST directos, membresías inactivas y organización inactiva.
- Una prueba `TestCase` crea datos relacionados de I1/I2, revierte únicamente la migración de metadatos de permiso de `access.0002` a `access.0001`, vuelve a migrar y compara identificadores, asociaciones y cantidades de organización, membresía, materia prima, receta, ingrediente y movimiento.
- Las pruebas HTTP también comprueban que una cuenta autorizada sin membresía llega al formulario después del login, puede abrirlo y no recibe una membresía automáticamente.

La primera ejecución correctiva de Actions, [run 48412047100](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48412047100), descubrió dos expectativas HTTP equivocadas porque la fixture no usaba el código reservado `i1-demo`, y un error de limpieza causado por el trigger de inmutabilidad de movimientos. No se modificó ni debilitó el trigger: se corrigió la fixture y se aisló la prueba de migración dentro de `TestCase`, de modo que la transacción de prueba revierte sus cambios sin ejecutar un borrado del historial.

La segunda ejecución, sobre el commit [`a937149`](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/a937149a5e51e7df5de29d2e73981f952f683ed3), pasó satisfactoriamente en PostgreSQL **17.12**: [Actions run 48412460782](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48412460782). Se ejecutaron **126/126 pruebas en 6,576 s**; se aplicó `access.0002_organization_create_permission`, `manage.py check` no detectó incidencias, `makemigrations --check --dry-run` indicó que no había cambios pendientes, y el servidor respondió HTTP 200 en login. El test de migración y las comprobaciones HTTP de listado/formulario forman parte de las 126 pruebas. La ejecución cubre la instalación limpia de CI; la prueba de migración conserva y compara los datos representativos descritos arriba.

En el entorno de esta sesión no se ejecutó PostgreSQL localmente: el `.venv` contiene un enlace al intérprete `/home/agent/...` que no existe; `psql` y Docker tampoco están disponibles. `python3 -m compileall -q apps config` y `git diff --check` sí finalizaron correctamente. Por tanto, el resultado PostgreSQL citado procede exclusivamente de Actions, no de una ejecución local ni de una interfaz visual en navegador. La verificación específica de UI se realizó mediante el cliente HTTP automatizado de Django.

Limitación conocida: las defensas de `Organization.code` cubren `save()`, `QuerySet.update()` y `bulk_update()` ordinarios; SQL directo y vías que evitan esos métodos pueden eludirlas. La prueba de migración usa filas representativas de I1/I2 en la base temporal de CI, no una copia de la instalación personal del estudiante. T18 permanece In Progress y pendiente de revisión/aceptación; no cambia la estimación de 3 h, el inicio efectivo 09/12/2026 ni la línea base 10–23/12/2026.

## Validación personal local comunicada por el estudiante — 09/12/2026

El estudiante informó que reprodujo la instalación de T18 en macOS, en una carpeta y base de datos independientes de su demostración I2. Según los resultados comunicados, sobre el commit `c0f116b` ejecutó **126/126 pruebas en 7,824 s**, aplicó migraciones, completó Django check sin incidencias y comprobó que no había migraciones pendientes. También informó que los seeds finalizaron y que el stock inicial era 2.000 ml de concentrado y 500 ml de esencia. Estos resultados son una validación personal del estudiante; no proceden de esta ejecución del agente y no se extrapolan a los flujos Playwright siguientes.

## Validación funcional autónoma del agente — GitHub Actions

La ejecución [Actions run 48425160250](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48425160250) completó con éxito sobre **PostgreSQL 17.12**, Chromium headless mediante **Playwright 1.63.0**, en el commit [`3e78ba0`](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/3e78ba02d68656fa0a9863ca886c9bfe1f75ce43). La base y las cuentas se crearon dentro del job aislado; las contraseñas de demostración se conservaron en memoria y no se publicaron. El job volvió a ejecutar **126/126 pruebas en 10,060 segundos**, las migraciones, Django check, makemigrations check, el arranque Django y la respuesta HTTP 200 de login.

El flujo Playwright pasó 10 escenarios automatizados y generó nueve capturas PNG auténticas más `RESULTADOS_T18_E2E.json` y el registro del servidor:

| Escenario | Resultado observado |
|---|---|
| Responsable consulta lista y detalle propios | HTTP 200; no ve controles de edición o desactivación; GET/POST de edición denegados con HTTP 403 y sin alterar el nombre. |
| Administración consulta y edita su organización | La edición visible se guardó y el detalle mostró el nuevo nombre. |
| Bartender | HTTP 403 al abrir la gestión de organizaciones. |
| Alta con permiso global directo | Cuenta sin membresía llega al formulario después del login y crea la organización; el sistema no crea membresía ni perfil automáticamente. |
| Permiso procedente de grupo y superusuario | Sin asignación directa, no aparece el enlace y la ruta de alta devuelve HTTP 403. |
| Administración de otro tenant | GET de detalle/edición y POST de edición ajenos devuelven HTTP 404; el nombre de la organización objetivo no se altera. |
| Desactivación lógica | Se desactiva la organización de prueba; membresía, materia prima, receta, ingrediente y movimiento siguen persistidos; saldo antes/después: 500.000000 ml. |
| Regresión de catálogo y stock I1/I2 | Catálogo renderizado por Chromium; saldos permanecen en 2000.000000 ml y 500.000000 ml. |

Las capturas están en el artefacto [evidencias-t18-42](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48425160250/artifacts/16344871571), disponible hasta el **09/03/2027**. Incluye `01_responsable_lista.png`, `02_responsable_consulta_solo_lectura.png`, `03_administracion_edicion_propia.png`, `04_bartender_denegado.png`, `05_alta_con_permiso_individual_sin_membresia.png`, `06_admin_de_otra_organizacion_denegado.png`, `07_baja_logica_y_relaciones_conservadas.png`, `08_regresion_catalogo_i1_i2.png` y `09_permiso_de_grupo_no_habilita_alta.png`.

Los intentos preliminares de automatización no se cuentan como validaciones: el primer workflow independiente no creó jobs; después se ajustó el soporte del navegador al runner y se corrigieron el `sys.path` y la ejecución ORM fuera del bucle de Playwright. El run final indicado arriba es el que pasó y publicó el artefacto.

La validación del agente usa una base nueva con registros semilla y entidades de tenant creadas únicamente para probar T18; no lee ni modifica la base local del estudiante. Los resultados personales de macOS se mantienen separados de esta ejecución CI. La PR #38 y la issue #25 permanecen abiertas; T18 y HU-I3-01 siguen In Progress hasta la revisión final.

## Validación del parche local para python:S3752

El run 48425160250 corresponde a la versión anterior al parche que limita el listado y el detalle a GET y HEAD. Sobre el parche pasaron las 11 pruebas de organización con SQLite en memoria, con los disparadores exclusivos de PostgreSQL omitidos durante esa ejecución.


## Validación integrada posterior al parche GET/HEAD

En el commit `17b62e2`, el [primer run del parche](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48432034353) pasó 127 pruebas en 7,621 segundos sobre PostgreSQL 17.12. La instalación de Chromium se detuvo por paquetes de fuentes ausentes en Ubuntu 26.04. El [flujo visual I1](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48432034639) terminó correctamente.

El commit `b4855d1` fijó Ubuntu 24.04 en la validación integrada, la misma imagen utilizada por el flujo visual I1. El [run 48432239548](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48432239548) pasó las **127 pruebas en 9,505 segundos** sobre PostgreSQL 17.12. Playwright completó los **10 escenarios** y generó **9 capturas**. El [artefacto evidencias-t18-44](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48432239548/artifacts/16348460301) incluye las capturas, el informe JSON y el registro del servidor.

El [análisis SonarQube de la PR sobre b4855d1](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/148761881520) informó **Quality Gate passed**. Las dos anotaciones python:S3752 quedaron resueltas. Quedan nueve anotaciones en el código nuevo: una de accesibilidad en el formulario, una por la ruta de plantilla repetida en la vista y siete en el guion Playwright (cuatro literales repetidos, un nombre de variable y dos excepciones redundantes).

## Revisión independiente y aceptación técnica — 10/12/2026

Agustín Arriola revisó el commit [ac51754](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/ac51754f4810d2e3f5bb5c1ab4126bdb6513e37c) y confirmó la conformidad con los criterios de aceptación de T18. Aceptó técnicamente la implementación y autorizó integrar la PR #38. El [run revisado](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48432661687) pasó 127/127 pruebas en PostgreSQL 17.12 en 9,480 segundos y 10 escenarios Playwright con 9 capturas. El [Quality Gate](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/148763475836) fue aprobado con 0 Security Hotspots reportados. Las evidencias para el informe y el portafolio corresponden al [artefacto evidencias-t18-45, ID 16346629226](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48432661687/artifacts/16346629226).

Las nueve incidencias se aceptan como mejoras no bloqueantes de T18. Durante T27 se revisará la semántica accesible del mensaje de estado del formulario. Durante T28 se considerarán la ruta de plantilla repetida en la vista y las siete anotaciones del guion Playwright (cuatro literales repetidos, el nombre de una variable y dos excepciones redundantes). También se revisará la configuración de cobertura durante T28 como seguimiento adicional. HU-I3-01 continúa en curso hasta completar T19.
