# T27 · Integración, interfaz y navegación

Issue #34 · Tarea común · estimación original de 2 h. Observación docente del 10/12/2026, resultado APROBADO: se mejora presentación HTML y navegación para eliminar dependencia de URL manuales.

## Auditoría y decisiones

Se conservaron las rutas nombradas de I1, I2 y T18–T26. Las páginas HTML existentes eran independientes y compartían poca presentación. Se añadió CSS común responsivo, navegación común con rutas Django nombradas y un enlace para saltar al contenido. Los enlaces a funciones de organización se muestran con el contexto de la organización autenticada. Las vistas siguen comprobando autorización en servidor.

El cambio aplica estilos de fondo claro, verde institucional, tipografía del sistema, tablas, formularios, botones, foco visible, alertas, estados vacíos y adaptación móvil. La batería integrada y Playwright se documentarán tras CI. La auditoría específica de accesibilidad y capturas previas/posteriores queda pendiente de T28.


## Validación integrada

Commit funcional probado c4f6d25013bae659c71ba6279186ea8f80d3e108. La ejecución [49698678942](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49698678942) pasó Django check, indicó ausencia de migraciones pendientes y completó 187 pruebas en PostgreSQL 17.12 en 47,754 s. La regresión Playwright existente [49698678930](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49698678930) pasó con capturas I1. SonarCloud aprobó el Quality Gate. Estas capturas no son evidencia específica de los informes ni de todos los flujos de T27. La revisión visual y funcional completa continúa prevista para T28.
