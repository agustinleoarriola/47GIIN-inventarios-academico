# Registro de asistencia de IA — T11

**Fecha:** 02/12/2026. **Tarea:** T11 / PB-022 / issue #12. **Herramienta:** ChatGPT Work. **Revisión:** pendiente del estudiante y del tutor principal.

## Asistencia utilizada

Se utilizó ChatGPT Work para revisar el diseño existente, preparar cambios de código y pruebas automatizadas, y redactar documentación de implementación y verificación. El estudiante debe revisar el código, los criterios de aceptación y los resultados antes de aceptar la tarea. La asistencia no sustituye la autoría, comprensión ni validación académica del estudiante.

**Commits correctivos de esta sesión:** [`34a98d7`](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/34a98d714870678d15416f694262bdbc4865c2f8) y [`ae21681`](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/ae21681ee7c3d9f6e15bc05d5a6699220d6bea09), `refs #12`.

## Artefactos generados o modificados

- Código del CRUD acotado y formularios: `apps/catalog/views.py`, `forms.py`, `urls.py` y plantillas.
- Casos automatizados T11 añadidos a `apps/catalog/tests.py`.
- Evidencia documentada en `docs/RESULTADOS_T11.md`.
- Actualizaciones acotadas en `docs/MATRIZ_ROLES.md`, `docs/MODELO_DATOS_I1.md`, `docs/TRAZABILIDAD_Y_CALIDAD_I1.md` y `README.md`.

## Verificación y límites

La revisión independiente informada por el tutor sobre `69ba2d7` fue 39/39 pruebas en PostgreSQL 16.2, sin incidencias de Django ni migraciones pendientes. No fue una ejecución de ChatGPT Work. Esta sesión ejecutó luego 43/43 pruebas en PostgreSQL 16.2, con 22 migraciones, `check` correcto y sin cambios de migración. La primera ejecución encontró fallos de validación de códigos duplicados y de visibilidad de materias sin presentaciones activas; ambos se corrigieron y la suite final pasó. Docker local no está disponible. El run anterior 46900160289 probó el código previo a la corrección. GitHub Actions finalizó con éxito sobre el commit `ae21681` en PostgreSQL 17.12: 43/43 pruebas, `check` sin incidencias y sin cambios de migración (run 46903506528). Este resultado posterior tampoco sustituye la revisión independiente pendiente del tutor ni la aceptación del estudiante.

El tutor principal comunicó una verificación independiente anterior, realizada sobre el commit `4895477` con PostgreSQL 16.2: 29/29 pruebas, 22 migraciones, `check` correcto y sin migraciones pendientes. Ese resultado no fue ejecutado por ChatGPT Work y precede a los cambios de T11.

La revisión independiente del tutor encontró los dos casos de unidad base no canónica y overflow de conversión. ChatGPT Work implementó las defensas, pruebas y documentación descritas; la aceptación de estas sugerencias está pendiente de revisión humana. Se intentó obtener capturas mediante Chromium; el lanzador disponible falla porque falta `/usr/lib/chromium/chromium`, por lo que no se generaron imágenes ni se declaró prueba manual visual. No se inventan horas efectivas ni resultados. T11 permanece abierta para revisión y aceptación.


## Verificación independiente posterior

El revisor informó una nueva verificación del commit `028aefa` en PostgreSQL 16.2: 43/43 pruebas superadas, 22 migraciones aplicadas, `check` sin incidencias, sin cambios de migración, y validación de los dos defectos corregidos y sus casos de persistencia/lectura. Esta ejecución pertenece al revisor y no se atribuye a ChatGPT Work. T11 está técnicamente validada; la aceptación funcional personal continúa pendiente.
