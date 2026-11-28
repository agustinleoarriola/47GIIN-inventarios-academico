# Plan de pruebas de I1 — todos los resultados pendientes de ejecución

**Trazabilidad:** cada caso PT-I1-01 a PT-I1-09 debe asociarse a una historia, criterio, issue, commit, resultado observado, evidencia y estado. Véase [TRAZABILIDAD_Y_CALIDAD_I1.md](TRAZABILIDAD_Y_CALIDAD_I1.md). También deberán revisarse los entregables de análisis y diseño de I1. Todos los resultados continúan pendientes.


Se emplearán exclusivamente productos y cuentas ficticios. Las pruebas deben registrar fecha, versión/commit, resultado observado y evidencia reproducible antes de considerarse superadas.

| ID | Historia | Escenario | Resultado esperado | Resultado observado |
|---|---|---|---|---|
| PT-I1-01 | HU-I1-01 | Credenciales válidas | Sesión iniciada | Pendiente |
| PT-I1-02 | HU-I1-01 | Contraseña incorrecta | Acceso rechazado | Pendiente |
| PT-I1-03 | HU-I1-01 | Bartender solicita vista restringida | Denegación en servidor | Pendiente |
| PT-I1-04 | HU-I1-01 | Responsable accede a vista autorizada | Acceso permitido | Pendiente |
| PT-I1-05 | HU-I1-01 | Solicitud sin sesión | Redirección o rechazo seguro | Pendiente |
| PT-I1-06 | HU-I1-02 | Producto ficticio guardado en PostgreSQL | Consulta de producto persistido | Pendiente |
| PT-I1-07 | HU-I1-02 | Convertir 0,7 L a ml con Decimal | Exactamente 700 ml | Pendiente |
| PT-I1-08 | HU-I1-02 | Convertir 0,05 L a ml con Decimal | Exactamente 50 ml | Pendiente |
| PT-I1-09 | HU-I1-02 | Persistir conversión como NUMERIC | Mantiene precisión al recuperar el registro | Pendiente |

**Criterio:** No usar `float` para cantidades con relevancia en inventario. Diferenciar conversiones de unidades de redondeos por presentación comercial, que se documentarán por separado.

**Observación:** Este archivo cubre solo pruebas de I1. El plan integral PB-017 (CRUD, consumos transaccionales, duplicados, reposición e informes) sigue pendiente.
