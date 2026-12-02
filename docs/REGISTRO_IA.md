# Registro de asistencia de IA — T11

**Fecha:** 02/12/2026. **Tarea:** T11 / PB-022 / issue #12. **Herramienta:** ChatGPT Work. **Revisión:** pendiente del estudiante y del tutor principal.

## Asistencia utilizada

Se utilizó ChatGPT Work para revisar el diseño existente, preparar cambios de código y pruebas automatizadas, y redactar documentación de implementación y verificación. El estudiante debe revisar el código, los criterios de aceptación y los resultados antes de aceptar la tarea. La asistencia no sustituye la autoría, comprensión ni validación académica del estudiante.

**Commit de implementación:** [`b0e0202`](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/b0e02029e2a530cef23ba2d1a60f4be55a146237).

## Artefactos generados o modificados

- Código del CRUD acotado y formularios: `apps/catalog/views.py`, `forms.py`, `urls.py` y plantillas.
- Casos automatizados T11 añadidos a `apps/catalog/tests.py`.
- Evidencia documentada en `docs/RESULTADOS_T11.md`.
- Actualizaciones acotadas en `docs/MATRIZ_ROLES.md`, `docs/MODELO_DATOS_I1.md`, `docs/TRAZABILIDAD_Y_CALIDAD_I1.md` y `README.md`.

## Verificación y límites

La ejecución final observada en esta sesión fue 39/39 pruebas sobre PostgreSQL 16.2; configuración Django correcta y sin migraciones pendientes. La primera ejecución encontró fallos de validación de códigos duplicados y de visibilidad de materias sin presentaciones activas; ambos se corrigieron y la suite final pasó. Docker local no está disponible. GitHub Actions confirmó posteriormente el 02/12/2026 que PostgreSQL 17.12 mediante Docker Compose superó el workflow, con 39/39 pruebas, `check` correcto y sin cambios de migración (run 46900160289).

El tutor principal comunicó una verificación independiente anterior, realizada sobre el commit `4895477` con PostgreSQL 16.2: 29/29 pruebas, 22 migraciones, `check` correcto y sin migraciones pendientes. Ese resultado no fue ejecutado por ChatGPT Work y precede a los cambios de T11.

Se intentó obtener capturas mediante Chromium; el lanzador disponible falla porque falta `/usr/lib/chromium/chromium`, por lo que no se generaron imágenes ni se declaró prueba manual visual. No se inventan horas efectivas ni resultados. T11 permanece abierta para revisión y aceptación.
