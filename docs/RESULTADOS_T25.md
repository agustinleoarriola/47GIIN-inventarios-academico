# T25 · Informe de stock bajo

Issue #32 · HU-I3-04 · PB-038/PB-015 · estimación original de 3 h.

Consulta de solo lectura sobre el saldo derivado del libro de movimientos. Incluye materias activas con configuración de reposición válida y saldo estrictamente inferior al mínimo. Excluye materias inactivas, configuraciones incompletas, suspendidas o inválidas, y saldos iguales o superiores al mínimo. Orden por nombre y clave. Columnas: materia prima, unidad base, saldo, mínimo y una solicitud relacionada.

La solicitud relacionada se elige sin duplicar filas, priorizando Pendiente, después Aprobada y finalmente la Rechazada más reciente. Si no existe, se muestra “Sin solicitud”. Responsable y Administración consultan su organización. Bartender no tiene acceso. La consulta no modifica datos.

Las pruebas y validaciones CI se documentarán con resultados reales.


## Decisiones de consistencia

La consulta ejecuta una transacción PostgreSQL en REPEATABLE READ sin bloquear las materias candidatas antes de leer configuración, saldo y solicitudes. El saldo continúa derivándose exclusivamente de InventoryMovement. La selección de solicitud es Pendiente, Aprobada más reciente, Rechazada más reciente y, finalmente, ninguna. Las rechazadas se muestran como referencia histórica y no como abastecimiento autorizado. La fila se construye una sola vez por materia. Las pruebas generan movimientos con `record_movement` y solicitudes mediante `register_preparation` y `review_request`, conservando eventos y transiciones autorizadas.

La validación CI y SonarCloud se registrarán con sus resultados reales. La captura específica de navegador queda prevista para T28 mientras no exista infraestructura de informes.


## Aceptación independiente y cierre

Aceptación favorable sobre 202c5d9c286b107178cf9c95017021825f0b96fc. CI integrada 49615621710: 185/185 pruebas en PostgreSQL 17.12 en 41,974 s, incluidas 7 T25 y 178 regresiones. Django check y migraciones satisfactorios. Regresión visual 49615620817. SonarCloud Quality Gate aprobado, cero incidencias nuevas. La prueba de dos conexiones verifica el aislamiento Repeatable Read de PostgreSQL en consultas SQL separadas. No constituye una prueba concurrente del endpoint del informe, que junto a Playwright específico queda pendiente para T28.
