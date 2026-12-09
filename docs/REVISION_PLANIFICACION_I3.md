# Revisión de la planificación de I3

**Fecha de revisión:** 09/12/2026  
**Estado:** ajustes solicitados incorporados; planificación documental integrada mediante PR #36.  
**Alcance revisado:** documentación, permisos previstos, reglas de solicitudes y trazabilidad. No es aprobación del profesor ni acredita implementación.

## Ajustes acordados

- Responsable de barra y Administración consultan los datos de su propia organización. Solo Administración con membresía activa en esa organización puede editarlos o desactivarlos; no se permite borrado físico.
- El alta de organización exige el permiso global explícito `organization.create`. En Django se representa con `access.create_organization`, asignado directamente a cuentas designadas. Una membresía o el perfil Administración no lo concede. El alta no crea membresías ni perfiles.
- Responsable de barra puede gestionar proveedores y configuraciones de reposición. Administración puede consultar ambos recursos sin modificarlos.
- Una necesidad posterior a una solicitud aprobada produce una alerta interna trazable, sin modificar la solicitud aprobada ni crear automáticamente otra solicitud que pueda duplicar las cantidades ya autorizadas. El Responsable debe revisar la alerta.
- La Definition of Done impide declarar Done una tarea o historia mientras queden criterios de aceptación obligatorios sin verificar.

## Elementos documentales verificados

- `SPRINT_3.md`: HU-I3-01, permisos de lectura/escritura, regla de alerta, T20 con proveedor opcional y dependencia parcial de T19, Definition of Done y registro de revisión.
- `MATRIZ_ROLES.md`: matriz explícita de lectura y escritura por perfil, permiso global y ausencia de asignación automática de membresías.
- `TRAZABILIDAD_Y_CALIDAD_I3.md`: casos de aceptación vinculados a los permisos y controles.
- `README.md`: navegación a planificación, trazabilidad y este registro.
- T22/T23 y HU-I3-03 conservan la alerta interna posterior a aprobación sin alterar ni duplicar solicitudes.

## Conservación de la planificación

Se mantienen la línea base 10–23/12/2026, las cinco historias, las once tareas T18–T28 y las 38 horas aprobadas por el estudiante. No se modifican los 48 elementos originales ni las estimaciones o fechas históricas de I1/I2. La implementación de I3 no se considera aprobada por el profesor.
