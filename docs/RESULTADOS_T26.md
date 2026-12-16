# T26 · Indicador de inventario

Issue #33 · HU-I3-05 · PB-039/PB-015 · estimación original de 1 h.

El indicador calcula el número de filas del selector compartido con T25 dentro de la lectura Repeatable Read y enlaza al informe de stock bajo. Responsable y Administración pueden consultarlo en su organización. Bartender recibe denegación. La vista es de solo lectura.

## Validación definitiva

Validación integrada [49620656347](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49620656347) sobre el commit 5dabc7c03a4652e37324690f025959cc7d8eb288: 187 pruebas superadas en PostgreSQL 17.12 en 33,641 s. Django check pasó y no hay migraciones pendientes. Las dos pruebas directas de T26 verifican cero/positivo, igualdad del conteo con las filas del informe, igualdad al mínimo, materia inactiva, permisos, aislamiento y lectura sin cambios. La regresión incluye siete pruebas de T25 para configuraciones suspendidas, datos externos persistidos, conservación de saldos e historial.

La [regresión visual](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49620656234) pasó. [SonarCloud](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/152815087766) aprobó el Quality Gate con cero incidencias nuevas. Las evidencias visuales corresponden a I1. La comprobación Playwright específica de informes sigue prevista para T28.
