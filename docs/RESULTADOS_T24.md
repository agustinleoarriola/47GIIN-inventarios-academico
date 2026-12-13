# T24 · Informe de movimientos

Issue #31 · HU-I3-04 · PB-037/PB-015 · estimación original de 3 h.

Objetivo PB-015: ofrecer una consulta de solo lectura del libro histórico para analizar movimientos por materia prima y período dentro de la organización autorizada. Los filtros son materia prima, fecha inicial y fecha final. Las fechas son inclusivas en Europe/Madrid. El límite superior se implementa como el inicio exclusivo del día posterior. Las columnas son fecha, materia prima, cantidad con su signo, unidad base, tipo y referencia de origen. El orden es cronológico descendente.

La vista valida identificadores, fechas, períodos invertidos y desbordamientos con respuesta 400 o 403 controlada. Responsable y Administración consultan su organización. Bartender y organizaciones ajenas no tienen acceso. La consulta no modifica movimientos ni saldo.

Pruebas específicas, suite PostgreSQL 17.12, Playwright y SonarCloud quedan documentadas tras la ejecución de CI. No se registran horas efectivas no medidas.
