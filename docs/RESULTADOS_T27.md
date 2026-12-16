# T27 · Integración, interfaz y navegación

Issue #34 · Tarea común · estimación original: 2 h. El esfuerzo real no está medido. La observación docente del 10/12/2026 fue APROBADO y pidió mejorar la presentación y la navegación para evitar la entrada manual de URL.

## Auditoría y decisiones

Se mantuvieron las rutas nombradas de I1, I2 y T18–T26, con CSS compartido, plantilla de navegación común, enlace de salto al contenido y vistas actuales autorizando cada petición. La barra presenta la organización y el perfil activos cuando hay una organización en contexto.

| Acceso visible | Perfil |
|---|---|
| Registrar preparación y registrar otra desde la confirmación | Bartender, solo en la organización de demostración que aún usa el flujo I1 |
| Recetas y catálogo/equivalencias | Responsable de barra y Administración, en la organización de demostración |
| Proveedores, configuración de reposición, solicitudes/alertas, movimientos, stock bajo e indicador | Responsable de barra y Administración, con la organización de la ruta |
| Escritura y gestión | Solo en las pantallas donde las reglas server-side existentes ya las autorizan; la navegación no concede permisos |

Se usan los valores reales `bartender`, `responsable_barra` y `administracion`. El login dirige a Bartender de la organización de demostración al alta de preparación. Si su membresía activa es de otra organización, dirige a un inicio de solo lectura con el contexto correcto y sin enlazarlo a datos I1. `protected_test` mantiene su restricción a Responsable/Administración.

Las vistas de catálogo, recetas y preparación antiguas siguen ligadas a `I1_DEMO_ORGANIZATION_CODE`; sus enlaces no aparecen al navegar otra organización. Las rutas organizativas de proveedores, reposición y reportes conservan el identificador de la organización seleccionada. No se modificó la autorización server-side.

## Presentación y accesibilidad

Las páginas HTML relevantes incluyen meta viewport y la navegación compartida. El enlace “Saltar al contenido” apunta al `main` enfocable; Playwright comprueba el foco con teclado. Se conserva el foco visible, el nombre accesible de navegación, enlaces de retorno existentes y los accesos a equivalencias y configuración de reposición. El formulario duplicado de cierre de sesión de `protected_test` se eliminó; queda un cierre común mediante POST y CSRF.

## Correcciones tras la revisión independiente

La ejecución [49698678930](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49698678930) falló: Playwright encontró dos botones “Cerrar sesión” en la pantalla protegida. Se eliminó el formulario redundante y se mantuvo el control compartido. Los tests por perfil y el recorrido de navegador se ajustaron a los enlaces del menú común sin eliminar sus comprobaciones. Se registraron y resolvieron además expectativas obsoletas de la suite y esperas de navegación/foco que no esperaban a que la página estuviera lista.

## Validación final acreditada

- Código y pruebas de aplicación: commit [04aba757525e24e40ea43687a6fbe0aeaed33d29](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/04aba757525e24e40ea43687a6fbe0aeaed33d29). Los commits posteriores en esta rama modifican únicamente el flujo de evidencia Playwright.
- [CI integrada 49708189767](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49708189767): 192/192 pruebas en PostgreSQL 17.12, 33,989 s; Django check sin incidencias; `makemigrations --check --dry-run` sin cambios; regresiones de navegador T18–T20 satisfactorias.
- [Playwright de navegación 49709146786](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49709146786): satisfactorio. Comprueba Responsable, Administración y Bartender, enlace de catálogo, inicio de sesión, denegación de Bartender, cierre único y salto al contenido mediante teclado. Capturas auténticas en [evidencias-visuales-i1, artefacto 16958542580](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49709146786/artifacts/16958542580).
- SonarCloud: [Quality Gate aprobado](https://sonarcloud.io/dashboard?id=agustinleoarriola_47GIIN-inventarios-academico&pullRequest=47), 0 incidencias nuevas, 0 aceptadas y 0 Security Hotspots. La métrica de cobertura de código nuevo es 0,0 %; T28 mantiene la configuración/seguimiento de cobertura.
- La salida del check de Sonar no incluye la clave de la incidencia histórica de accesibilidad. Se aplicaron el foco accesible y la navegación por teclado; la identificación y verificación de cierre por clave queda en la auditoría integral de accesibilidad planificada para T28. La batería visual completa y la comparación anterior/posterior también permanecen en T28.

## Cierre e integración posrevisión · 16/12/2026

La revisión independiente aceptó T27 sobre `fa86fcc521d952b118cc469de6d9b229f6efb7bf`. La PR [#47](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/pull/47) se integró en main mediante merge commit [`f9e4a69`](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/f9e4a694292411983e551c76eb32592cce3878d8). No había cambios posteriores al commit revisado.

- CI posintegración [49711383955](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49711383955): **192/192 pruebas**, PostgreSQL 17.12, 34,079 s; migraciones aplicadas, `Django check` sin incidencias y `makemigrations --check --dry-run` sin cambios pendientes.
- Regresión visual posintegración [49711383966](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49711383966): satisfactoria; artefacto [16959661620](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49711383966/artifacts/16959661620).
- La CI publicó evidencias de navegador para T18 [16958869526](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49711383955/artifacts/16958869526), T19 [16960516261](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49711383955/artifacts/16960516261) y T20 [16959413398](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49711383955/artifacts/16959413398).
- SonarCloud aprobó el Quality Gate en la PR y el check posintegración [153132721517](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/153132721517) terminó satisfactoriamente, confirmado en la revisión independiente de cierre.
- Issue #34 cerrada tras los checks. Se conserva la estimación de 2 h y no se registran horas efectivas.

T28 comienza en la rama `feature/t28-integrated-validation`; los resultados y la matriz inicial de su auditoría se documentan en [AUDITORIA_INICIAL_T28.md](AUDITORIA_INICIAL_T28.md). T28 y la iteración permanecen abiertos.
