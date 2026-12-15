# T24 · Informe de movimientos

Issue #31 · HU-I3-04 · PB-037/PB-015 · estimación original de 3 h.

Objetivo PB-015: consulta de solo lectura del libro histórico por materia prima y período dentro de la organización autorizada. Filtros por producto, fecha inicial y fecha final. Las fechas son inclusivas en Europe/Madrid y el límite superior es el inicio exclusivo del día posterior. Columnas: fecha, materia prima, cantidad con signo, unidad base, tipo y referencia de origen. Orden descendente por fecha y clave.

Las entradas inválidas o períodos invertidos responden 400. Un identificador inválido o una materia de otra organización responde 403. Responsable y Administración consultan su organización. Bartender y organizaciones ajenas no tienen acceso. Las pruebas comparan movimientos y saldo antes y después de consultar y cubren dos materias, extremos temporales, signos y orden.

La corrección final cubre la localización española de cantidades, el aislamiento 404 de organizaciones ajenas, movimientos externos excluidos del libro consultado y errores de fecha visibles. Las pruebas y evidencias de CI, Playwright y SonarCloud se añadirán con sus resultados reales.


## Validación final sobre 122b7c3

La ejecución integrada [49543852788](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49543852788) finalizó correctamente con 178 pruebas en PostgreSQL 17.12. La regresión de navegador [49543852708](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49543852708) también finalizó correctamente y conservó el artefacto [evidencias-visuales-i1](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49543852708/artifacts/16882585176). SonarCloud aprobó el Quality Gate, con 0 Security Hotspots y 1 incidencia nueva. El conector no expone la regla, ubicación ni mensaje de esa incidencia, por lo que queda documentada para revisión de mantenibilidad sin impacto funcional ni de seguridad.

Las pruebas T24 verifican localización decimal, fechas límite, errores comprensibles, filtros por dos materias, Administración, Bartender, aislamiento 404, exclusión de movimientos externos, signos, unidades, tipos, referencias, orden y saldo sin efectos. La captura publicada corresponde a la regresión visual existente I1. El flujo CI no incluye un escenario Playwright específico de T24, por lo que esa evidencia específica queda pendiente de una ejecución dedicada.


## Aceptación independiente

La revisión independiente de T24 es favorable sobre el commit b13898275e37f71e366836117431146b743664a6. Se aceptan los criterios funcionales y las 178/178 pruebas. La captura específica del informe y la investigación de la incidencia SonarCloud quedan trasladadas a T28.
