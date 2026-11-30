# T6 (PB-020) — autenticación y autorización inicial

**Fecha de implementación y verificación:** 30/11/2026.  
**Issue:** [#6 — HU-I1-01](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/6).  
**Estado:** código, migración y pruebas implementados; pendiente de revisión del estudiante. Issue abierta.  
**Trazabilidad:** HU-I1-01 → PB-020 → issue #6 → casos PT-I1-01 a PT-I1-05.

## Alcance implementado

- Inicio y cierre de sesión mediante vistas de autenticación de Django; el cierre requiere POST y CSRF.
- Modelos `Organization` y `OrganizationMembership`, con unicidad organización/usuario, perfil y estado activo.
- Perfiles ficticios Bartender, Responsable de barra y Administración.
- Pantalla `/acceso/prueba/` restringida en servidor a Responsable de barra y Administración.
- Cuentas ficticias idempotentes con `python manage.py seed_i1_demo`. Cada contraseña nueva se genera aleatoriamente, se almacena solo como hash de Django y se imprime una vez en la consola; no se incluye en el repositorio.
- Plantillas simples en español para login y pantalla protegida.
- Ocho pruebas automatizadas: cinco casos PT-I1, cierre de sesión, membresía inactiva y organización inactiva.

No se implementaron el catálogo, conversiones, modelos de T8–T10 ni permisos definitivos para futuras funciones. El control de acceso de catálogo se integrará cuando exista esa funcionalidad.

## Decisión de autorización por organización

`OrganizationMembership.profile` es la fuente efectiva de autorización. Cada solicitud protegida comprueba en el servidor que el usuario, la membresía y la organización estén activos y que el perfil pertenezca al conjunto permitido. La restricción única permite un perfil efectivo por usuario y organización.

Esta decisión evita usar grupos globales de Django como fuente de permisos entre organizaciones. Es una concreción respecto del dibujo inicial de T4, que mostraba una relación con `auth_group`; el perfil se guarda directamente en la membresía. No cambian los tres perfiles ni la matriz de permisos. La decisión y su revisión pendiente se anotan también en los documentos de roles y modelo de datos.

## Verificación ejecutada en esta sesión

Se creó un entorno virtual local temporal con Python 3.12.14, Django 5.2.19, Psycopg 3.3.9 y pgserver 0.1.4. Los binarios PostgreSQL incluidos por pgserver iniciaron PostgreSQL 16.2. La política del entorno bloqueó sockets Unix; el servidor se inició escuchando solo en `127.0.0.1` por TCP. No se usó SQLite.

| Comprobación | Resultado observado |
|---|---|
| PostgreSQL | PostgreSQL 16.2 |
| `python manage.py makemigrations access --check --dry-run` | No se detectaron cambios pendientes respecto de la migración. |
| `python manage.py migrate` | Migraciones estándar y la migración `access.0001_initial` aplicadas correctamente. |
| Consulta `django_migrations` | 19 filas totales: 18 migraciones estándar y 1 migración de `access`. |
| `python manage.py check` | 0 incidencias. |
| `python manage.py test apps.access` | 8 pruebas, todas superadas. |
| `python manage.py seed_i1_demo` | Creó 3 cuentas/membresías ficticias; la segunda ejecución fue idempotente y no restableció contraseñas. |
| `python manage.py runserver` + `GET /admin/login/` | Servidor iniciado; respuesta HTTP 200. |

### Casos de aceptación

| Caso | Resultado | Estado |
|---|---|---|
| PT-I1-01 — login válido | Inicio de sesión redirige a la pantalla protegida; acceso Responsable HTTP 200. | Superado |
| PT-I1-02 — credenciales incorrectas | El formulario no autentica al usuario ni crea sesión. | Superado |
| PT-I1-03 — Bartender | Petición autenticada a la pantalla restringida recibe HTTP 403 en el servidor. | Superado |
| PT-I1-04 — Responsable y Administración | Ambos perfiles reciben HTTP 200. | Superado |
| PT-I1-05 — anónimo | Redirección HTTP 302 a login; no se revela la pantalla. | Superado |
| Membresía inactiva | No concede permiso; respuesta HTTP 403. | Superado |
| Organización inactiva | No concede permiso; respuesta HTTP 403. | Superado |
| Cierre de sesión | POST de logout termina la sesión; la ruta protegida deja de estar disponible. | Superado |

## Diferencias y pendientes

- La ejecución local usó PostgreSQL 16.2 con los binarios de pgserver 0.1.4, no la imagen Docker `postgres:17.12-bookworm`. La validación del Compose previsto queda pendiente.
- El escaneo automático de secretos queda pendiente. La revisión manual de los archivos T6 no encontró credenciales fijas; los datos de prueba usan contraseñas aleatorias y hashes.
- Esta verificación de T6 no acredita la consulta de catálogo, las conversiones ni los criterios de HU-I1-02.
- La generación se ejecutó en un entorno virtual local con las versiones de proyecto fijadas. No se registran horas de trabajo.
- T4 dibujaba grupo Django asociado a membresía; T6 materializa el perfil en la membresía para mantener el ámbito por organización. Requiere revisión del estudiante.

## Archivos técnicos

- `apps/access/models.py`: organización y membresía.
- `apps/access/authorization.py`: política de perfiles por membresía activa.
- `apps/access/views.py`, `urls.py` y plantillas: pantalla protegida.
- `apps/access/management/commands/seed_i1_demo.py`: cuentas ficticias reproducibles.
- `apps/access/migrations/0001_initial.py`: esquema inicial.
- `apps/access/tests.py`: pruebas automatizadas.
- [Plan de pruebas de I1](PRUEBAS_I1.md) y [matriz de trazabilidad](TRAZABILIDAD_Y_CALIDAD_I1.md).

La issue #6 permanece abierta hasta que el estudiante revise el diseño, confirme los resultados y acepte el alcance parcial implementado.


## Revisión independiente del tutor principal (30/11/2026)

El tutor principal revisó el código y ejecutó independientemente las ocho pruebas de `apps.access` sobre PostgreSQL 16.2. Resultados comunicados: 8/8 superadas; 19 migraciones aplicadas en la base de pruebas; `python manage.py check` con 0 incidencias; `python manage.py makemigrations --check --dry-run` sin cambios pendientes. Esta verificación se registra como ejecución del tutor principal y no se atribuye a la sesión de ChatGPT Work. La issue #6 permanece abierta.
