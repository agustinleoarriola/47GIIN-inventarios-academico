# Validación funcional final de I1

**Fecha de ejecución:** 01/12/2026 (Europe/Madrid)  
**Commit del código ejecutado:** `4895477fc261aaf6dd515c879088aeac1b905abe`  
**Entorno:** Python 3.12.14, Django 5.2.19, psycopg 3.3.9 y PostgreSQL 16.2 mediante pgserver 0.1.4. Base de datos local nueva `i1validation`, creada para esta comprobación. La validación no se realizó con Docker Compose/PostgreSQL 17.12.  
**Datos:** organización, usuarios, materias primas y presentaciones ficticios. Las contraseñas temporales se generaron localmente y no se guardaron en el repositorio.

## HU-I1-01 — Acceso seguro

| Comprobación | Resultado observado |
| --- | --- |
| Login de Bartender | Correcto; respuesta de redirección HTTP 302 tras autenticarse. |
| Login de Responsable de barra | Correcto; respuesta HTTP 302 tras autenticarse. |
| Login de Administración | Correcto; respuesta HTTP 302 tras autenticarse. |
| Pantalla de prueba protegida | Responsable y Administración: HTTP 200. Bartender: HTTP 403. |
| Rutas protegidas sin sesión | Redirección HTTP 302 a `/accounts/login/`. |
| Cierre de sesión | POST de logout: HTTP 302. La siguiente petición protegida redirigió al login (HTTP 302). |
| Credenciales incorrectas y casos de membresía/organización inactiva | Cubiertos por la suite automatizada de acceso; ver sección de pruebas. |

## HU-I1-02 — Consulta inicial y equivalencias

| Comprobación | Resultado observado |
| --- | --- |
| Acceso al catálogo | Responsable de barra y Administración: HTTP 200. Bartender: HTTP 403. |
| Presentación comercial de 0,7 L | La respuesta del catálogo mostró la equivalencia exacta `700,000000 ml`. |
| Presentación comercial de 0,05 L | La respuesta del catálogo mostró la equivalencia exacta `50,000000 ml`. |
| Aislamiento por organización, membresía inactiva y otras validaciones del catálogo | Cubiertos por las pruebas automatizadas de catálogo. |

## Comprobaciones técnicas

- `python manage.py migrate --noinput`: aplicado sobre la base nueva; 22 migraciones registradas.
- `python manage.py check`: sin incidencias.
- `python manage.py makemigrations --check --dry-run`: sin cambios pendientes.
- `python manage.py test apps.access apps.units apps.catalog -v 1`: 29 pruebas ejecutadas, 29 superadas.
- La suite cubre autenticación y permisos, conversiones y precisión decimal, persistencia, catálogo, aislamiento por organización y entradas no válidas.

## Alcance y limitaciones de esta evidencia

Los flujos manuales se comprobaron mediante el cliente HTTP de Django contra la aplicación ejecutada con PostgreSQL real. La suite automatizada se ejecutó sobre PostgreSQL 16.2. No se realizaron cambios en el código ni en el Product Backlog.

No se adjunta captura visual de navegador: el navegador disponible no pudo conectarse al servidor local `127.0.0.1:41719` por el aislamiento de red entre el navegador y el entorno de ejecución. Por tanto, esta evidencia acredita respuestas HTTP y resultados de pruebas, no una captura de pantalla visual.

Las historias HU-I1-01 y HU-I1-02 permanecen pendientes de aceptación personal del estudiante. La comprobación no cierra issues ni implica aceptación académica.

## Aceptación y cierre de I1 — 01/12/2026

Tras revisar los diez criterios de las dos historias y la validación funcional registrada en este documento, se confirmó la aceptación del incremento y se actualizaron las dos tarjetas a Done. La vista Sprint 1 se recargó y verificó: 2 historias y 10 tareas técnicas en Done, 28/28 criterios de tarea y 10/10 criterios de historia verificados, 29/29 pruebas superadas y 30 h de estimación original. La ejecución CI en PostgreSQL 17.12 complementa la comprobación funcional en PostgreSQL 16.2. En el momento de ese cierre aún no se disponía de capturas visuales de la aplicación (obtenidas posteriormente, véase el apartado siguiente); no se atribuye aprobación docente ni validación operativa por Paradiso Valencia. Se conserva la desviación de seis días naturales respecto del fin previsto (25/11), sin modificar Product Backlog, estimaciones ni I2.

## Evidencias visuales posteriores al cierre — 01/12/2026

La ejecución [46711280497 de GitHub Actions](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46711280497), correspondiente al commit `6d7bb5fb10dc0bf6c919ae6269453a9842338725`, arrancó PostgreSQL 17.12 mediante Docker Compose, instaló las dependencias en un entorno limpio y realizó comprobaciones con Chromium/Playwright sobre el servidor Django. Las validaciones del navegador finalizaron correctamente. El artefacto `evidencias-visuales-i1` contiene ocho PNG: login anónimo, credenciales incorrectas, acceso y catálogo de Responsable, acceso y catálogo de Administración, denegación de Bartender y redirección después de cerrar sesión. Las capturas son de datos ficticios. El artefacto conserva una copia descargable durante 30 días. Esta evidencia complementa la ejecución histórica sobre PostgreSQL 16.2; no altera su alcance ni las fechas de cierre. No se modificó el código funcional, los estados de las tareas ni el Product Backlog.
