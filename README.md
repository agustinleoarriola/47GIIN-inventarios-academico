# 47GIIN — Sistema académico de inventarios y abastecimiento

Repositorio de desarrollo para la asignatura **47GIIN — Proyecto de Ingeniería del Software (VIU)**. Proyecto académico de gestión de inventarios, recetas y abastecimiento. Se trabaja únicamente con datos ficticios.

**Metodología:** Single Scrum. T12 y T13 fueron aceptadas funcionalmente el 02/12/2026. T14 fue aceptada el 03/12/2026 e integrada mediante PR #21 en `main` (`0e7690f`); la suite posintegración pasó 88/88 en PostgreSQL 16.2 y [Actions/PostgreSQL 17.12](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/47004682621) verificó 88/88. T15 comienza en `feat/t15-preparations-consumption`, pendiente de revisión; T16 y T17 no se han iniciado.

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
- [Resultados de T12 — modelo de recetas](docs/RESULTADOS_T12.md)
- [Resultados de T13 — CRUD de recetas](docs/RESULTADOS_T13.md)
- [Resultados y verificación de T14 — movimientos](docs/RESULTADOS_T14.md)
- [Resultados de T15 — preparaciones y consumos](docs/RESULTADOS_T15.md)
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

El módulo parcial de recetas se consulta en `/recetas/`: Responsable de barra y Administración tienen lectura; solo Responsable puede modificar recetas y componentes. Los ingredientes retirados se conservan lógicamente si tienen historial y no intervienen en futuras preparaciones. T14 añade un libro inmutable de movimientos y un saldo derivado; el comando inicial de stock ficticio es `python manage.py seed_i2_initial_stock` tras `seed_i1_demo` y `seed_i1_catalog`. T15 registra preparaciones y consumos desde `/preparaciones/` para Bartender autenticado: preparación, snapshots y movimientos solo se crean en el registro atómico inicial; los históricos son inmutables en el modelo y mediante triggers PostgreSQL. T16 añade claves de solicitud idempotentes, bloqueo de materias primas afectadas y rechazo atómico del stock insuficiente. Estos controles requieren PostgreSQL; las verificaciones de aplicación no sustituyen las restricciones de la base ni protegen contra SQL directo con privilegios administrativos. Para resultados, limitaciones y pruebas consulta [RESULTADOS_T15.md](docs/RESULTADOS_T15.md) y [RESULTADOS_T16.md](docs/RESULTADOS_T16.md).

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
