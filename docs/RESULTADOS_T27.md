# T27 · Integración, interfaz y navegación

Issue #34 · Tarea común · estimación original de 2 h. Observación docente del 10/12/2026, resultado APROBADO: se mejora presentación HTML y navegación para eliminar dependencia de URL manuales.

## Auditoría y decisiones

Se conservaron las rutas nombradas de I1, I2 y T18–T26. Las páginas HTML existentes eran independientes y compartían poca presentación. Se añadió CSS común responsivo, navegación común con rutas Django nombradas y un enlace para saltar al contenido. Los enlaces a funciones de organización se muestran con el contexto de la organización autenticada. Las vistas siguen comprobando autorización en servidor.

El cambio aplica estilos de fondo claro, verde institucional, tipografía del sistema, tablas, formularios, botones, foco visible, alertas, estados vacíos y adaptación móvil. La batería integrada y Playwright se documentarán tras CI. La auditoría específica de accesibilidad y capturas previas/posteriores queda pendiente de T28.
