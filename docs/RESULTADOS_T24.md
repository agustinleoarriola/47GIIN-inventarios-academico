# T24 · Informe de movimientos

Issue #31 · HU-I3-04 · PB-037/PB-015 · estimación original de 3 h.

Objetivo PB-015: consulta de solo lectura del libro histórico por materia prima y período dentro de la organización autorizada. Filtros por producto, fecha inicial y fecha final. Las fechas son inclusivas en Europe/Madrid y el límite superior es el inicio exclusivo del día posterior. Columnas: fecha, materia prima, cantidad con signo, unidad base, tipo y referencia de origen. Orden descendente por fecha y clave.

Las entradas inválidas o períodos invertidos responden 400. Un identificador inválido o una materia de otra organización responde 403. Responsable y Administración consultan su organización. Bartender y organizaciones ajenas no tienen acceso. Las pruebas comparan movimientos y saldo antes y después de consultar y cubren dos materias, extremos temporales, signos y orden.

La corrección final cubre la localización española de cantidades, el aislamiento 404 de organizaciones ajenas, movimientos externos excluidos del libro consultado y errores de fecha visibles. Las pruebas y evidencias de CI, Playwright y SonarCloud se añadirán con sus resultados reales.
