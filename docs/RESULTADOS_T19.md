# T19 · CRUD de proveedores

Inicio el 10/12/2026 desde main en `3d004ac`. Issue #26, PB-023, HU-I3-01. Estimación original de 4 h y línea base del 10 al 23/12/2026. Revisión independiente aceptada el 10/12/2026.

## Validación del 10/12/2026

El [commit de implementación](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/a60365eed5629db3c30016f5c5bed19f1bac9614) añadió el CRUD y sus pruebas. El [commit validado](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/02775cce4810b99ff0f957d4f791a54b32b381c4) reutilizó el nombre sintético del proveedor editado en el guion de navegador.

En el [run 48441913630](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48441913630), Ubuntu 24.04, Python 3.12.14 y Django 5.2.19 ejecutaron la suite contra PostgreSQL 17.12. La migración `catalog.0002_supplier` se aplicó correctamente. `manage.py check` pasó y `makemigrations --check --dry-run` indicó que los modelos estaban al día. Pasaron **134/134 pruebas en 10,911 s**: 127 de regresión y siete de T19.

Las pruebas específicas cubren unicidad por organización, código reutilizable entre organizaciones, organización obligatoria, campos manipulados, CRUD, permisos por perfil, membresía y organización inactivas, accesos directos, aislamiento y bloqueo del borrado físico ordinario. La prueba de migración conserva una presentación preexistente, su materia prima y su organización.

Playwright 1.63.0 ejecutó en Chromium los recorridos de Responsable (alta, edición y baja lógica), Administración (consulta) y Bartender (acceso denegado). El [artefacto evidencias-t19-49](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48441913630/artifacts/16353095071) contiene el resultado JSON con el SHA y cuatro capturas PNG. Los flujos previos de T18 también pasaron en esta ejecución.

El [Quality Gate de la PR](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/148795782363) pasó con cero anotaciones tras corregir un literal repetido en el guion de T19. Las nueve mejoras no bloqueantes registradas en T18 mantienen su seguimiento en T27/T28. PT-I3-01, PT-I3-12 y PT-I3-13 tienen cobertura parcial para proveedores; la restricción de nuevas asignaciones de proveedores inactivos y la conservación de referencias desde presentaciones se verificarán cuando T20 incorpore esa relación.

## Aceptación técnica independiente · 10/12/2026

Agustín Arriola confirmó que la implementación del [commit revisado 503d7d4](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/503d7d46d454f2d6abba7b0e17171888304adc79) cumple el alcance de T19 y autorizó integrar la PR #39. El único cambio desde el commit probado 02775cc fue este documento. La revisión confirmó las 134 pruebas en PostgreSQL 17.12 (10,911 s, siete específicas de T19), los recorridos Playwright del artefacto evidencias-t19-49 y el Quality Gate aprobado con cero incidencias nuevas y cero Security Hotspots.

HU-I3-01 continúa en curso hasta verificar en T20 la asociación opcional proveedor–presentación y sus restricciones. La estimación de T19 se mantiene en 4 h y las mejoras no bloqueantes de T18 conservan su seguimiento en T27/T28.
