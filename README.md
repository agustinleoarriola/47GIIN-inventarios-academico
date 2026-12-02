# 47GIIN — Sistema académico de inventarios y abastecimiento

Repositorio de desarrollo para la asignatura **47GIIN — Proyecto de Ingeniería del Software (VIU)**. Proyecto académico de gestión de inventarios, recetas y abastecimiento. Se trabaja únicamente con datos ficticios.

**Metodología:** Single Scrum. **Estado:** integración parcial T5–T10 verificada en PostgreSQL 16.2; suite I1 de 29 pruebas superada y flujo HTTP de acceso/catálogo comprobado el 30/11/2026. El 01/12/2026 se completó además la [verificación Docker Compose/PostgreSQL 17.12](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46703802378) (29/29 pruebas) y el escaneo especializado de secretos. Las diez tareas I1 están cerradas técnicamente; las dos historias fueron aceptadas y cerradas el 01/12/2026.

**Actualización de I2 (02/12/2026):** T11 fue aceptada e integrada mediante la PR #18. GitHub Actions verificó el merge commit sobre PostgreSQL 17.12 con 43/43 pruebas ([run 46906860820](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46906860820)); el detalle está en [RESULTADOS_T11.md](docs/RESULTADOS_T11.md). T12, de modelado de recetas e ingredientes, está en revisión en la [PR #19](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/pull/19), desde una rama separada. Su suite pasó 60/60 pruebas en PostgreSQL 16.2 y 60/60 en [GitHub Actions/PostgreSQL 17.12](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46924882039). El CRUD de T13 y T14–T16 no ha comenzado.

## Seguimiento
- [Sprint 2 — planificación propuesta y pruebas previstas](docs/SPRINT_2.md)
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
