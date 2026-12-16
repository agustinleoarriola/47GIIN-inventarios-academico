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


## Verificación complementaria en T28 · 16/12/2026

La limitación indicada en el cierre original (“prueba de dos conexiones SQL; no prueba concurrente del endpoint”) queda cubierta por `test_report_snapshot_stays_consistent_during_concurrent_write`, incorporada en el commit T28 [d35945a](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/d35945a6b2ae38526745010476f1b4d42b315e7d). La prueba ejecuta la vista real mediante Django Client y dos conexiones PostgreSQL independientes: el informe conserva configuración, saldo y solicitud desde una misma instantánea REPEATABLE READ mientras un Responsable modifica configuración y escribe movimiento/solicitud tras establecerse la instantánea. La aserción compara la respuesta anterior con el estado persistido posterior.

La prioridad de solicitudes se reforzó con consumos y servicios históricos válidos. Se comprueba una materia bajo mínimo sin solicitud y la selección única/determinista entre estados coexistentes. La lectura sin efectos compara snapshots no vacíos de movimientos, solicitudes, eventos y alertas, además de saldos.

En la [CI 49714409409](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49714409409) pasaron 194/194 pruebas sobre PostgreSQL 17.12 (41,183 s), Django check y migraciones. Esta evidencia complementaria no cambia retrospectivamente el resultado original de T25 ni la lógica de negocio aceptada.
