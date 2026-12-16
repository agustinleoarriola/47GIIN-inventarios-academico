# Matriz de actores, perfiles y permisos

**Fecha de elaboración:** 29/11/2026  
**Estado:** política de roles documentada; autorización mínima de I1 implementada y probada en T6. Los permisos de funciones futuras y la revisión del estudiante siguen pendientes.  
**Issue:** [#2 — PB-003](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/2).

Los tres perfiles ficticios previstos son **Bartender**, **Responsable de barra** y **Administración**. Esta política sirve al escenario académico y no describe reglas reales de ningún establecimiento. Las decisiones de acceso del primer incremento mantienen la matriz previa del repositorio: el Responsable y Administración pueden consultar la página protegida de I1; el Bartender no. HU-I1-02 es una historia de consulta del perfil Responsable. Administración se incluye como perfil autorizado para el escenario de pruebas.

## Matriz mínima de I1

| Acción / recurso | Bartender | Responsable de barra | Administración | Alcance |
|---|---|---|---|---|
| Iniciar sesión | Permitido | Permitido | Permitido | I1 |
| Consultar la página de prueba protegida | Denegado | Permitido | Permitido | I1 |
| Consultar el catálogo inicial ficticio con presentación y equivalencia | Denegado | Permitido | Permitido | I1; responde a HU-I1-02 |
| Abrir configuración administrativa | Denegado | Denegado | Permitido | Solo se documenta como límite de rol; no es función implementada en I1 |
| Acceso anónimo a recursos protegidos | Denegado | Denegado | Denegado | I1 |

“Permitido” significa que la política del servidor autoriza la petición si el usuario está autenticado y pertenece al perfil indicado. Una respuesta visual que oculte un enlace sin comprobar la petición en el servidor no satisface este diseño.

## Operaciones del producto completo

La propuesta aprobada contempla módulos adicionales y mantiene el CRUD completo de usuarios y perfiles en el diseño integral. La autorización detallada para dichas operaciones no está fijada en las fuentes revisadas; por tanto, no se asignan permisos futuros por intuición.

| Operación futura | Bartender | Responsable | Administración | Estado |
|---|---|---|---|---|
| Alta, edición y baja lógica de productos/proveedores | Pendiente | Pendiente | Pendiente | Definir en diseño global antes de implementarla |
| Alta, edición y composición de recetas | Denegado | Permitido | Solo lectura | Decisión acotada para T13/HU-I2-02; Administración no recibe permiso de escritura |
| Registrar consumos y movimientos | Pendiente | Pendiente | Pendiente | Definir junto con reglas del circuito y sus controles |
| Revisar solicitudes internas de reposición | Pendiente | Pendiente | Pendiente | Confirmar en los requisitos de esa historia |
| Consultar auditoría, informes y datos de organización | Pendiente | Pendiente | Pendiente | Definir en el modelo de permisos completo |
| Crear usuarios, asignar perfiles y administrar configuración | Denegado | Denegado | Pendiente de concretar | Diseño futuro; no implementar en I1 |

La propuesta aprobada describe el registro manual de preparaciones, movimientos y reposición, y prevé cuentas/perfiles de prueba configurados inicialmente; no exige un CRUD administrativo de usuarios para el primer prototipo. La tabla futura queda deliberadamente abierta hasta el refinamiento de esas historias y su validación académica.

## Concreción acotada de T15 — registro de preparación

El Bartender con membresía activa puede registrar preparaciones válidas en su organización. La autorización se aplica en el servidor tanto al formulario como al detalle. Esta autorización limitada crea únicamente movimientos de consumo negativos generados por el servicio transaccional de preparación; no permite al Bartender modificar recetas, materias primas ni registrar movimientos generales. Responsable de barra y Administración no acceden a la interfaz de registro de preparación en T15. Los controles de duplicidad de solicitud, insuficiencia de existencias y concurrencia pertenecen a T16 y aún no están implementados ni aceptados.

## Reglas de aplicación

1. La autenticación identifica al usuario; para I1, la membresía activa de la organización determina el perfil autorizado. No se usan grupos globales para decidir permisos entre organizaciones.
2. Cada solicitud protegida se valida en el servidor, incluso si llega directamente a la URL.
3. Sin usuario autenticado o sin permiso aplicable, el sistema deniega la acción y no revela el recurso protegido.
4. Las cuentas y registros usados durante I1 serán ficticios. No se guardarán contraseñas en texto claro ni credenciales reales.
5. La configuración y administración global de usuarios no se incluyen en I1; los datos de prueba se prepararán de forma controlada cuando comience la implementación.

## Criterios de aceptación documental de T2

- Los tres roles y sus permisos mínimos de I1 están especificados.
- El diseño contiene casos permitidos y denegados para orientar PT-I1-03, PT-I1-04 y PT-I1-05.
- Se distingue el alcance de I1 del diseño completo y se mantienen sin asignar las reglas futuras no aprobadas.
- Estado de verificación: **autorización de I1 implementada; el tutor principal revisó el código y ejecutó independientemente 8/8 pruebas de acceso sobre PostgreSQL 16.2 el 30/11/2026. La revisión y validación del estudiante siguen pendientes; los permisos del producto completo no están definidos.**

## Trazabilidad y fuentes

- PB-003 y HU-I1-01; [issue #2](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/2).
- [Requisitos de I1](REQUISITOS_I1.md), en particular RF-I1-02 y RF-I1-03.
- Propuesta definitiva aprobada, secciones «Control de acceso e integridad», «CRUD que se implementarán en el prototipo» y «Entorno tecnológico y metodológico», pp. 4, 6–9.
- «Requisitos para el desarrollo práctico de la asignatura», apartado sobre usuarios y perfiles funcionales, p. 1.
- [Planificación de I1](SPRINT_1.md) y matriz de [trazabilidad y calidad](TRAZABILIDAD_Y_CALIDAD_I1.md).

El alcance de PB-003 sigue siendo parcial: esta matriz no sustituye el diseño global de permisos ni cierra la issue.

## Concreción aplicada en T6 (30/11/2026)

Los permisos mínimos de la matriz se mantienen. Para cumplir el aislamiento por organización, el perfil efectivo se almacena en `OrganizationMembership.profile`; el servidor no consulta grupos globales de Django para autorizar la pantalla de I1. La membresía y la organización deben estar activas. Bartender recibe denegación; Responsable de barra y Administración quedan autorizados. En la revisión independiente del tutor principal (30/11/2026), las ocho pruebas de `apps.access` superaron. La decisión queda pendiente de validación del estudiante.


## Concreción acotada de T11 — Sprint 2 (02/12/2026)

La política de lectura del catálogo en I1 se conserva. Para T11, la membresía activa con perfil **Responsable de barra** puede crear, editar y dar de baja lógicamente materias primas y presentaciones comerciales. **Administración** conserva la consulta de I1 y no recibe permisos de escritura en T11, porque la planificación no requiere ampliar ese rol. **Bartender** continúa sin acceso al catálogo. Los permisos se verifican en el servidor; ocultar acciones en la plantilla es solo una ayuda de interfaz. La resolución de objetos también filtra por organización. Esta decisión cubre únicamente T11; no asigna permisos para los CRUD globales de organización, proveedores, recetas o movimientos.

La cobertura automatizada local de estos permisos se registra en [RESULTADOS_T11.md](RESULTADOS_T11.md). La revisión del tutor y la aceptación personal están pendientes.


## Concreción acotada de T13 — gestión de recetas (02/12/2026)

Para el incremento T13, la consulta de recetas se permite a Responsable de barra y Administración, en coherencia con la lectura del catálogo de I1. El alta, la edición, la gestión de ingredientes y la baja lógica se limitan a Responsable de barra: la historia HU-I2-02 identifica ese perfil como actor y no existe una decisión aprobada para ampliar la escritura a Administración. Bartender no accede al módulo. La autorización se aplica en el servidor mediante la membresía activa; los objetos se resuelven dentro de la organización de dicha membresía. Esta regla cubre únicamente T13 y no define los permisos del sistema completo.


## Concreción acotada de T14 — movimientos (02/12/2026)

T14 no añade una pantalla ni endpoints para movimientos. El servicio de registro para operaciones de usuario exige una membresía activa del perfil **Responsable de barra** en la organización del movimiento; el modelo vuelve a verificar esa asociación. Las altas de Bartender y Administración por dicho servicio se deniegan. La carga inicial ficticia queda disponible solo como comando de gestión local, limitado al código de organización de demostración y con etiqueta explícita de actor automatizado; no supone un permiso operativo nuevo para Administración. HU-I2-03 y T15 aún definirán el permiso de Bartender para registrar preparaciones/consumos. Esta decisión provisional se limita a T14 y queda pendiente de revisión del estudiante/tutor; no cierra el diseño global de PB-003.


## Concreción prevista de permisos para I3 (aún no implementada)

Esta matriz concreta los permisos que se aplicarán durante I3. No revoca ni amplía retrospectivamente las autorizaciones implementadas en I1/I2: la lectura inicial del catálogo por Responsable de barra y Administración, la escritura del catálogo limitada a Responsable en T11, la lectura de recetas por ambos perfiles y escritura limitada a Responsable en T13, y el permiso operativo del Bartender para registrar preparaciones válidas en T15 se mantienen.

| Acción / recurso de I3 | Bartender | Responsable de barra | Administración | Regla de autorización prevista |
|---|---|---|---|---|
| Consultar datos de su organización | Denegado | Permitido | Permitido | Membresía activa en esa organización; consulta de solo lectura y autorización server-side. |
| Editar o desactivar su organización | Denegado | Denegado | Permitido | Además de la membresía activa, requiere perfil Administración en la misma organización; no admite borrado físico. |
| Dar de alta una organización | Denegado por defecto | Denegado por defecto | Denegado por defecto | Requiere el permiso global explícito `organization.create`; no se deriva de una membresía ni del perfil Administración. En Django se representará mediante el permiso de modelo `access.create_organization`, asignado explícitamente a cuentas designadas. |
| Consultar proveedores | Denegado | Permitido | Permitido | Lectura de solo lectura limitada a la organización de la membresía activa. |
| Crear, editar o desactivar proveedores | Denegado | Permitido | Denegado | Membresía activa de Responsable de barra en la organización correspondiente. |
| Consultar configuraciones de reposición | Denegado | Permitido | Permitido | Lectura de solo lectura limitada a la organización de la membresía activa. |
| Crear o modificar mínimos, objetivos y presentación de reposición | Denegado | Permitido | Denegado | Membresía activa de Responsable de barra; presentación y materia prima deben pertenecer a la misma organización. La asociación proveedor–presentación se incluye en T20 y requiere que T19 esté disponible. |
| Consultar solicitudes de reposición | Denegado | Permitido | Permitido | Solo solicitudes de la organización de la membresía activa. |
| Actualizar, aprobar o rechazar solicitudes Pendientes | Denegado | Permitido | Denegado | Responsable de barra; registrar actor/fecha e historial. La solicitud Aprobada permanece inmutable. |
| Consultar informes e indicador de inventario | Denegado | Permitido | Permitido | Lectura, autorización en el servidor e aislamiento por organización. |
| Registrar preparaciones válidas | Permitido, solo operación | Denegado en la interfaz operativa | Denegado en la interfaz operativa | Se conserva el permiso acotado de I2/T15; no concede CRUD de catálogo, recetas, solicitudes o movimientos generales. |

### Alta de organización y asignación de acceso

El permiso global `organization.create` se concede explícitamente a cuentas designadas para aprovisionamiento por el propietario/operador de la plataforma; no es un permiso predeterminado de ninguno de los tres perfiles. En Django, la capacidad se implementará con el permiso de modelo `access.create_organization` (app `access`, codename `create_organization`) y una asignación explícita de ese permiso al usuario autorizado. La membresía no concede ni implica esta capacidad. Crear una organización no crea membresías, no asigna perfiles y no habilita el acceso a ningún usuario, incluido quien realizó el alta. La incorporación de cada usuario exige una operación separada y explícita de creación de membresía y asignación de perfil, sujeta a autorización administrativa. Las consultas y escrituras posteriores vuelven a verificar la membresía activa y el tenant en servidor. La planificación de I3 no crea por sí misma una pantalla de administración global ni implementa este permiso.

Los permisos de esta sección son reglas planificadas para I3, no evidencia de implementación o pruebas. Cualquier criterio obligatorio pendiente impedirá marcar la tarea o historia correspondiente como Done.

## Concreción implementada en T18 (09/12/2026)

La primera tarea de I3 reutiliza `Organization` y `OrganizationMembership`. Responsable y Administración pueden consultar únicamente organizaciones activas donde cada usuario tiene una membresía activa; ambos perfiles obtienen solo lectura. Edición y desactivación lógica requieren Administración con membresía activa en esa misma organización. Bartender no accede al módulo. El permiso global de alta se materializa como `access.create_organization`; la aplicación no lo infiere de los perfiles ni de las membresías, y el alta no crea membresías. Esta sección describe T18; los permisos de proveedores, reposición e informes siguen pendientes de sus tareas.

La autorización efectiva de alta exige una asignación directa e individual del permiso en `user.user_permissions`. Una concesión a un grupo, la respuesta afirmativa de `User.has_perm()` por grupo/superusuario, una membresía activa o el perfil Administración no bastan. El enlace de la interfaz y el endpoint aplican la misma comprobación. La concesión corresponde a las cuentas designadas explícitamente para aprovisionamiento.


## Roles efectivos verificados al cierre de I3 · 16/12/2026

Esta tabla reconcilia la política inicial y las reglas posteriores; las secciones anteriores se conservan como historial de planificación y no deben leerse como permisos actuales.

| Módulo/acción | Bartender | Responsable de barra | Administración |
|---|---|---|---|
| Inicio de sesión / seleccionar organización asignada activa | Sí | Sí | Sí |
| Registrar preparación y generar consumo confirmado | Sí, solo su organización y mediante flujo autorizado | No | No |
| Organizaciones, proveedores, catálogo/materias, unidades, recetas | No | Consulta y gestión donde está habilitada | Solo consulta donde está habilitada |
| Configurar umbrales/presentación de reposición | No | Consulta y gestión | Solo consulta |
| Solicitudes, historial y alertas | No | Consulta y revisión/gestión permitida | Solo consulta |
| Informe de movimientos, stock bajo e indicador | No | Consulta | Consulta |
| Crear organización mediante permiso global explícito | No por perfil | No por perfil | No por perfil; permiso directo separado |

La navegación oculta acciones no autorizadas, pero cada vista conserva autorización server-side, membresía activa, organización activa y aislamiento. La matriz describe módulos implementados en I3; rutas antiguas de I1/I2 que siguen ligadas a la organización de demostración quedan sujetas a esa limitación documentada en T27.
