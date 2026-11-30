# Plan de pruebas de I1 — acceso y conversión verificados, catálogo pendiente

**Trazabilidad:** cada caso PT-I1-01 a PT-I1-09 se asocia a historia, criterio, issue, resultado y evidencia en [TRAZABILIDAD_Y_CALIDAD_I1.md](TRAZABILIDAD_Y_CALIDAD_I1.md). PT-I1-01 a PT-I1-05 se ejecutaron como pruebas automatizadas de T6; PT-I1-07 a PT-I1-09 se ejecutaron en T10 el 30/11/2026 sobre PostgreSQL 16.2. PT-I1-06 sigue pendiente hasta que exista el catálogo T9.


Se emplearán exclusivamente productos y cuentas ficticios. Las pruebas deben registrar fecha, versión/commit, resultado observado y evidencia reproducible antes de considerarse superadas.

| ID | Historia | Escenario | Resultado esperado | Resultado observado |
|---|---|---|---|---|
| PT-I1-01 | HU-I1-01 | Credenciales válidas | Sesión iniciada y pantalla protegida permitida | HTTP 302 al destino y HTTP 200 en pantalla; superada en `apps/access/tests.py` |
| PT-I1-02 | HU-I1-01 | Contraseña incorrecta | Acceso rechazado sin sesión | HTTP 200 con formulario de error y sin `_auth_user_id`; superada en `apps/access/tests.py` |
| PT-I1-03 | HU-I1-01 | Bartender solicita vista restringida | Denegación en servidor | HTTP 403; superada en `apps/access/tests.py` |
| PT-I1-04 | HU-I1-01 | Responsable y Administración acceden a vista autorizada | Acceso permitido | HTTP 200 para ambos perfiles; superada en `apps/access/tests.py` |
| PT-I1-05 | HU-I1-01 | Solicitud sin sesión | Redirección o rechazo seguro | HTTP 302 a login con parámetro `next`; superada en `apps/access/tests.py` |
| PT-I1-06 | HU-I1-02 | Producto ficticio guardado en PostgreSQL | Consulta de producto persistido | Pendiente |
| PT-I1-07 | HU-I1-02 | Convertir 0,7 L a ml con Decimal | Exactamente 700 ml | 0.700000 L → 700.000000 ml; superada en `apps/units/tests.py` |
| PT-I1-08 | HU-I1-02 | Convertir 0,05 L a ml con Decimal | Exactamente 50 ml | 0.050000 L → 50.000000 ml; superada en `apps/units/tests.py` |
| PT-I1-09 | HU-I1-02 | Persistir conversión como NUMERIC | Mantiene precisión al recuperar el registro | Valor exacto recuperado y tipo PostgreSQL `numeric`; superada en `apps/units/tests.py` |

**Criterio:** No usar `float` para cantidades con relevancia en inventario. Diferenciar conversiones de unidades de redondeos por presentación comercial, que se documentarán por separado.

**Observación:** Este archivo cubre solo pruebas de I1. El plan integral PB-017 (CRUD, consumos transaccionales, duplicados, reposición e informes) sigue pendiente.
