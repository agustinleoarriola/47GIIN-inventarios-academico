# 47GIIN — Sistema académico de inventarios y abastecimiento

Repositorio de desarrollo para la asignatura **47GIIN — Proyecto de Ingeniería del Software (VIU)**. Proyecto académico de gestión de inventarios, recetas y abastecimiento. Se trabaja únicamente con datos ficticios.

**Metodología:** Single Scrum. **Estado:** T5/T6 verificados; T8 define las reglas de unidades y T10 implementa la conversión decimal en PostgreSQL 16.2. El catálogo T9 y la validación Docker Compose/PostgreSQL 17.12 siguen pendientes.

## Seguimiento
- [Product Backlog aprobado (48 elementos)](https://github.com/users/agustinleoarriola/projects/1/views/1)
- [Vista I1 — núcleo candidato](https://github.com/users/agustinleoarriola/projects/1/views/2)
- [Sprint 1 — planificación](https://github.com/users/agustinleoarriola/projects/1/views/3)
- [Sprint 1 — alcance y desglose técnico](docs/SPRINT_1.md)
- [Resultados y estado de T5 — PB-019](docs/RESULTADOS_T5.md)\n- [Resultados y estado de T6 — PB-020](docs/RESULTADOS_T6.md)
- [Diseño de unidades I1 — PB-007](docs/DISEÑO_UNIDADES_I1.md)
- [Resultados y estado de T8 — PB-007](docs/RESULTADOS_T8.md)
- [Resultados y estado de T10 — PB-024](docs/RESULTADOS_T10.md)
- [Requisitos y criterios de I1 (T1)](docs/REQUISITOS_I1.md)
- [Matriz de roles y permisos (T2)](docs/MATRIZ_ROLES.md)
- [Arquitectura inicial (T3)](docs/ARQUITECTURA_I1.md)
- [Submodelo de datos inicial (T4)](docs/MODELO_DATOS_I1.md)
- [Pruebas previstas](docs/PRUEBAS_I1.md)
- [Registro de propuesta de replanificación](docs/CAMBIO_CRONOGRAMA_I1.md)
- [Aclaraciones docentes contrastadas (28/11)](docs/CRITERIOS_DOCENTES_2026-11-28.md)
- [Planificación I1 v7: referencia docente y desglose](docs/PLANIFICACION_I1_REFERENCIA_DOCENTE_v7.md)
- [Trazabilidad y validación del Sprint 1](docs/TRAZABILIDAD_Y_CALIDAD_I1.md)
- [Registro de asistencia mediante IA](docs/REGISTRO_IA.md)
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

La configuración no usa SQLite. Para crear las tres cuentas ficticias de demostración ejecuta `python manage.py seed_i1_demo`; las contraseñas aleatorias solo se muestran al crearlas y nunca se guardan en el repositorio. Login: `/accounts/login/`; pantalla autorizada: `/acceso/prueba/`; cierre de sesión mediante POST desde la pantalla. El catálogo y su pantalla T9 no están implementados; las reglas y conversión de unidades están documentadas en T8/T10. Consulta [RESULTADOS_T5.md](docs/RESULTADOS_T5.md) y [RESULTADOS_T6.md](docs/RESULTADOS_T6.md) para los resultados y límites de cada verificación.
