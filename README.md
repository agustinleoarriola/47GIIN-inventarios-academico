# 47GIIN — Sistema académico de inventarios y abastecimiento

Repositorio de desarrollo para la asignatura **47GIIN — Proyecto de Ingeniería del Software (VIU)**. Proyecto académico de gestión de inventarios, recetas y abastecimiento. Se trabaja únicamente con datos ficticios.

**Metodología:** Single Scrum. T11–T17 fueron aceptadas dentro de sus alcances e integradas en `main`. T17 se integró mediante PR #24 en el merge commit `1c67001`; la validación posintegración pasó 115/115 en PostgreSQL 17.12 con [Actions run 47644612031](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/47644612031). El estudiante cerró funcionalmente I2 el 06/12/2026; las historias HU-I2-01, HU-I2-02 y HU-I2-03 están Done dentro del alcance implementado. I3 conserva su línea base 10–23/12/2026; T18 comenzó efectivamente el 09/12/2026 en una rama independiente y está pendiente de verificación y revisión. La planificación integrada mediante PR #36 y sus ajustes se documentan en [SPRINT_3.md](docs/SPRINT_3.md) y [REVISION_PLANIFICACION_I3.md](docs/REVISION_PLANIFICACION_I3.md).

## Seguimiento
- [Corrección de etiquetas de interfaz derivada de observación docente (T27)](docs/OBSERVACION_DOCENTE_UI_I3.md)
- [Sprint 2 — planificación propuesta y pruebas previstas](docs/SPRINT_2.md)
- [Sprint 3 — planificación formalizada para revisión](docs/SPRINT_3.md)
- [Sprint 3 · Planificación (GitHub Projects)](https://github.com/users/agustinleoarriola/projects/1/views/5)
- [Trazabilidad y casos de aceptación previstos de I3](docs/TRAZABILIDAD_Y_CALIDAD_I3.md)
- [Registro de revisión de la planificación de I3](docs/REVISION_PLANIFICACION_I3.md)
- [Modelo de datos incremental de I3](docs/MODELO_DATOS_I3.md)
- [Resultados de T18 — gestión de organización](docs/RESULTADOS_T18.md)
- [Evaluación docente y retrospectiva de I1](docs/RETROSPECTIVA_I1.md)
- [Product Backlog aprobado (48 elementos)](https://github.com/users/agustinleoarriola/projects/1/views/1)
- [Vista I1 — núcleo candidato](https://github.com/users/agustinleoarriola/projects/1/views/2)
- [Sprint 1 — planificación](https://github.com/users/agustinleoarriola/projects/1/views/3)
- [Sprint 1 — alcance y desglose técnico](docs/SPRINT_1.md)
- [Resultados y estado de T5 — PB-019](docs/RESULTADOS_T5.md)
- [Resultados y estado de T6 — PB-020](docs/RESULTADOS_T6.md)
- [Resultados de verificación e integración T7](docs/RESULTADOS_T7.md)
- [Diseño de unidades I1 — PB-007](docs/DISEÑO_UNIDADES_I1.md)
- [Resultados y estado de T8 — PB-007](docs/RESULTADOS_T8.md)
- [Resultados y estado de T9 — PB-022](docs/RESULTADOS_T9.md)
- [Resultados y estado de T10 — PB-024](docs/RESULTADOS_T10.md)
- [Resultados y estado de T11 — PB-022](docs/RESULTADOS_T11.md)
- [Resultados de T12 — modelo de recetas](docs/RESULTADOS_T12.md)
- [Resultados de T13 — CRUD de recetas](docs/RESULTADOS_T13.md)
- [Resultados y verificación de T14 — movimientos](docs/RESULTADOS_T14.md)
- [Resultados de T15 — preparaciones y consumos](docs/RESULTADOS_T15.md)
- [Resultados de verificación integrada I2 — T17](docs/RESULTADOS_I2.md)
- [Modelo de datos del incremento I2](docs/MODELO_DATOS_I2.md)
- [Trazabilidad y validación de I2](docs/TRAZABILIDAD_Y_CALIDAD_I2.md)
- [Requisitos y criterios de I1 (T1)](docs/REQUISITOS_I1.md)
- [Matriz de roles y permisos (T2)](docs/MATRIZ_ROLES.md)
- [Arquitectura inicial (T3)](docs/ARQUITECTURA_I1.md)
- [Submodelo de datos inicial (T4)](docs/MODELO_DATOS_I1.md)
- [Pruebas previstas](docs/PRUEBAS_I1.md)
- [Registro de propuesta de replanificación](docs/CAMBIO_CRONOGRAMA_I1.md)
- [Aclaraciones docentes contrastadas (28/11)](docs/CRITERIOS_DOCENTES_2026-11-28.md)
- [Planificación I1 v7: referencia docente y desglose](docs/PLANIFICACION_I1_REFERENCIA_DOCENTE_v7.md)
- [Validación funcional final de I1](docs/VALIDACION_FUNCIONAL_FINAL_I1_2026-12-01.md)
- [Trazabilidad y validación del Sprint 1](docs/TRAZABILIDAD_Y_CALIDAD_I1.md)
- [Estructura de informes y memoria final](docs/GUIA_CIERRES_Y_ENTREGA_FINAL.md)

El módulo parcial de recetas se consulta en `/recetas/`: Responsable de barra y Administración tienen lectura; solo Responsable puede modificar recetas y componentes. Los ingredientes retirados se conservan lógicamente si tienen historial y no intervienen en futuras preparaciones. T14 añade un libro inmutable de movimientos y un saldo derivado; para datos de demostración ficticios, después de `seed_i1_demo` y `seed_i1_catalog`, ejecuta `python manage.py seed_i2_initial_stock` y `python manage.py seed_i2_demo`. T15 permite al Bartender autenticado registrar una preparación en `/preparaciones/alta/`; el detalle muestra consumos y referencias, mientras que `python manage.py show_i2_demo_stock` consulta los saldos actuales en modo de solo lectura. Preparación, snapshots y movimientos solo se crean en el registro atómico inicial; los históricos son inmutables en el modelo y mediante triggers PostgreSQL. T16 añade claves de solicitud idempotentes, bloqueo de materias primas afectadas y rechazo atómico del stock insuficiente. Estos controles requieren PostgreSQL; las verificaciones de aplicación no sustituyen las restricciones de la base ni protegen contra SQL directo con privilegios administrativos. Consulta [RESULTADOS_T15.md](docs/RESULTADOS_T15.md), [RESULTADOS_T16.md](docs/RESULTADOS_T16.md) y [RESULTADOS_I2.md](docs/RESULTADOS_I2.md) para alcance, resultados y límites.

## Convenciones de trazabilidad
- Cada tarea técnica del Sprint 1 conserva su referencia `PB-###` del Product Backlog.
- Las diez issues del repositorio representan tareas de ejecución, sin duplicar elementos del proyecto público.
- Los commits de implementación deben citar la issue mediante `refs #N`; usar `closes #N` solo al satisfacer sus criterios de aceptación.
- Completar una tarea parcial de la iteración no implica cerrar el elemento PB original.

## Privacidad y alcance
Este es un repositorio **académico** y solo debe contener datos ficticios. No almacenar recetas o información comercial real, contraseñas, claves, datos personales ni configuración de producción. Antes de entregar, comprobar desde una sesión sin iniciar sesión que el repositorio, sus issues y los documentos de planificación resultan accesibles al profesor.

## Configuración T5 — entorno de desarrollo

Se requiere Python 3.12.14 y Docker Compose para iniciar PostgreSQL 17.12. Sustituye los valores de `.env.example` en una copia local `.env`; nunca subas ese archivo. Después ejecuta:

~~~sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
# Configura `.env` antes de iniciar la base de datos.
docker compose up -d db
set -a
. ./.env
set +a
python manage.py migrate
python manage.py check
python manage.py runserver
~~~

La configuración no usa SQLite. Para crear las tres cuentas ficticias de demostración ejecuta `python manage.py seed_i1_demo`; las contraseñas aleatorias solo se muestran al crearlas y nunca se guardan en el repositorio. Después ejecuta `python manage.py seed_i1_catalog` para cargar de forma idempotente dos materias primas ficticias y sus presentaciones; no sobrescribe valores divergentes. Login: `/accounts/login/`; pantalla protegida: `/acceso/prueba/`; catálogo: `/catalogo/` (Responsable de barra y Administración pueden consultar; solo Responsable puede modificar las materias y presentaciones activas); cierre de sesión mediante POST desde la pantalla protegida. El alcance integral de PB-022 sigue pendiente. Consulta [RESULTADOS_T5.md](docs/RESULTADOS_T5.md), [RESULTADOS_T6.md](docs/RESULTADOS_T6.md), [RESULTADOS_T9.md](docs/RESULTADOS_T9.md), [RESULTADOS_T10.md](docs/RESULTADOS_T10.md) y [RESULTADOS_T11.md](docs/RESULTADOS_T11.md) para los resultados y límites de cada verificación.


## Reconciliación documental de I3 · 16/12/2026

El encabezado y las secciones históricas de I1/I2 reflejan el estado en la fecha en que fueron redactados. A la fecha de esta actualización, T18–T27 están integradas/aceptadas según sus informes; T28 continúa abierta en PR #48 hasta revisión independiente final. I3 no se declara cerrada ni se afirma que los 48 elementos del Product Backlog estén completados. Se conservan las fechas y las 38 h de línea base; no se han inventado horas efectivas.

Para un entorno limpio de demostración I1–I2/I3 se requiere PostgreSQL 17.12 y los pasos de la sección de instalación anterior. Una vez migrada la base, se pueden ejecutar los seeds sintéticos idempotentes en este orden:

~~~sh
python manage.py seed_i1_demo
python manage.py seed_i1_catalog
python manage.py seed_i2_initial_stock
python manage.py seed_i2_demo
~~~

El flujo visual integrado de 11 preparaciones se crea con datos sintéticos aislados por el workflow [evidencias T28](.github/workflows/evidence-t28.yml); no reutiliza credenciales ni datos de un negocio. Consulta la [guía reproducible de demostración](docs/GUIA_DEMOSTRACION_I3.md), [RESULTADOS_I3.md](docs/RESULTADOS_I3.md), [RESULTADOS_T28.md](docs/RESULTADOS_T28.md) y la [matriz PT-I3](docs/AUDITORIA_INICIAL_T28.md).


## Cierre técnico de I3 · 16/12/2026

I3 quedó técnicamente cerrada después de aceptar T28, integrar la PR #48 (merge commit a4af83f996647abc409f949cc3a8669b4669d862), cerrar la issue #35 y superar 194/194 pruebas posintegración en PostgreSQL 17.12. Ver [RESULTADOS_I3.md](docs/RESULTADOS_I3.md) y [RESULTADOS_T28.md](docs/RESULTADOS_T28.md). La línea base 10–23/12/2026 y las 38 h estimadas se conservan; el esfuerzo real no está medido. No se declara completo el Product Backlog de 48 elementos.

La issue está cerrada. El estado T28 → Done de GitHub Projects queda pendiente de actualización/verificación, ya que el tablero no fue accesible en la sesión. SonarCloud aprobó el Quality Gate, aunque su análisis de main reportó 19 incidencias nuevas según el período base; la revisión de sus detalles queda pendiente. No se atribuyen a T28 sin evidencia.
