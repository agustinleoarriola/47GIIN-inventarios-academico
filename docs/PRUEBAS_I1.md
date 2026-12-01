# Plan de pruebas de I1 — acceso, catálogo de lectura y conversiones verificados; CRUD integral pendiente

**Actualización del 01/12/2026:** las limitaciones de entorno, capturas y aceptación descritas para las ejecuciones anteriores corresponden al momento de esas comprobaciones. Posteriormente se verificó [Docker Compose/PostgreSQL 17.12 y la suite de I1](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46703802378), se cerró I1 con sus dos historias y diez tareas en Done y se obtuvieron [ocho capturas funcionales](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46711280497). Los resultados históricos se conservan; este cierre no equivale a aprobación docente ni cierre del PB integral.

**Trazabilidad:** cada caso PT-I1-01 a PT-I1-09 se asocia a historia, criterio, issue, resultado y evidencia en [TRAZABILIDAD_Y_CALIDAD_I1.md](TRAZABILIDAD_Y_CALIDAD_I1.md). PT-I1-01 a PT-I1-05 se ejecutaron como pruebas automatizadas de T6; PT-I1-07 a PT-I1-09 se ejecutaron en T10 el 30/11/2026 sobre PostgreSQL 16.2. PT-I1-06 se ejecutó en T9: consulta de dos materias primas ficticias persistidas y muestra de equivalencias exactas; ver `apps/catalog/tests.py` y `docs/RESULTADOS_T9.md`.


Se emplearán exclusivamente productos y cuentas ficticios. Las pruebas deben registrar fecha, versión/commit, resultado observado y evidencia reproducible antes de considerarse superadas.

| ID | Historia | Escenario | Resultado esperado | Resultado observado |
|---|---|---|---|---|
| PT-I1-01 | HU-I1-01 | Credenciales válidas | Sesión iniciada y pantalla protegida permitida | HTTP 302 al destino y HTTP 200 en pantalla; superada en `apps/access/tests.py` |
| PT-I1-02 | HU-I1-01 | Contraseña incorrecta | Acceso rechazado sin sesión | HTTP 200 con formulario de error y sin `_auth_user_id`; superada en `apps/access/tests.py` |
| PT-I1-03 | HU-I1-01 | Bartender solicita vista restringida | Denegación en servidor | HTTP 403; superada en `apps/access/tests.py` |
| PT-I1-04 | HU-I1-01 | Responsable y Administración acceden a vista autorizada | Acceso permitido | HTTP 200 para ambos perfiles; superada en `apps/access/tests.py` |
| PT-I1-05 | HU-I1-01 | Solicitud sin sesión | Redirección o rechazo seguro | HTTP 302 a login con parámetro `next`; superada en `apps/access/tests.py` |
| PT-I1-06 | HU-I1-02 | Materias primas ficticias y presentaciones desde PostgreSQL | Listado accesible y equivalencias exactas | Dos registros persistidos, renderizados; 0,7 L → 700 ml y 0,05 L → 50 ml; PT-I1-06 superada en `apps/catalog/tests.py` |
| PT-I1-07 | HU-I1-02 | Convertir 0,7 L a ml con Decimal | Exactamente 700 ml | 0.700000 L → 700.000000 ml; superada en `apps/units/tests.py` |
| PT-I1-08 | HU-I1-02 | Convertir 0,05 L a ml con Decimal | Exactamente 50 ml | 0.050000 L → 50.000000 ml; superada en `apps/units/tests.py` |
| PT-I1-09 | HU-I1-02 | Persistir conversión como NUMERIC | Mantiene precisión al recuperar el registro | Valor exacto recuperado y tipo PostgreSQL `numeric`; superada en `apps/units/tests.py` |

**Criterio:** No usar `float` para cantidades con relevancia en inventario. Diferenciar conversiones de unidades de redondeos por presentación comercial, que se documentarán por separado.

**Observación:** Este archivo cubre solo pruebas de I1. El plan integral PB-017 (CRUD, consumos transaccionales, duplicados, reposición e informes) sigue pendiente.


**Precisión de entrada:** se verificó el rechazo de `Decimal("0.7000009")` antes de que `NUMERIC(24,6)` lo redondee. El rechazo está probado en `MeasuredQuantity.objects.create()`, `QuerySet.update()`, `bulk_create()` y en la presentación comercial. SQL directo puede eludir la preparación ORM; ese límite se documenta, no se considera cubierto por las pruebas de aplicación.

**Entorno T9:** pruebas locales sobre PostgreSQL 16.2 mediante pgserver 0.1.4; Docker Compose/PostgreSQL 17.12 sigue pendiente.


## Integración T7 — 30/11/2026

La suite `python manage.py test apps.access apps.units apps.catalog -v 2` se ejecutó sobre PostgreSQL 16.2 en base temporal nueva: 29/29 pruebas superadas (8 acceso, 11 unidades/precisión, 10 catálogo). El flujo HTTP con `runserver` confirmó login, consulta autorizada con las dos equivalencias, aislamiento de otra organización, acceso anónimo redirigido, denegación HTTP 403 al Bartender y logout. Detalles, comandos, estados y límites: [RESULTADOS_T7.md](RESULTADOS_T7.md).

Docker Compose/PostgreSQL 17.12 y capturas visuales no se verificaron; se explican como pendientes en los resultados T7.
