# Requisitos de las historias de usuario de I1

**Fecha de elaboración:** 29/11/2026  
**Estado:** especificación documental para revisión del estudiante; no implica implementación ni pruebas ejecutadas.  
**Issue:** [#1 — PB-002](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/1).

Este documento detalla solo los requisitos de las dos historias seleccionadas para el primer incremento. Conserva el alcance aprobado: acceso según perfil y consulta inicial de materias primas ficticias con equivalencias exactas. No amplía el alcance ni declara completados los elementos originales del Product Backlog.

## Historias de usuario conservadas

### HU-I1-01 — Acceso seguro

**Como** integrante autorizado del equipo, **quiero** iniciar sesión y acceder únicamente a las funciones permitidas por mi perfil, **para** proteger las operaciones del sistema.

**Criterios de aceptación:** (1) un usuario de prueba con credenciales válidas puede iniciar sesión; (2) las credenciales incorrectas no conceden una sesión autenticada; (3) el servidor autoriza cada función protegida conforme al perfil; ocultar enlaces en la interfaz no cuenta como control; (4) un usuario anónimo no obtiene contenido protegido; (5) se registran pruebas de autorización permitida y denegada antes de afirmar que la historia está verificada.

### HU-I1-02 — Consulta inicial y equivalencias

**Como** responsable, **quiero** consultar materias primas ficticias con su presentación comercial y equivalencia exacta en unidades base, **para** interpretar correctamente las cantidades antes de registrar consumos.

**Criterios de aceptación:** (1) al menos una materia prima ficticia está persistida en PostgreSQL y disponible para consulta; (2) el resultado identifica presentación comercial y unidad base con su equivalencia; (3) se representan correctamente `0,7 L = 700 ml` y `0,05 L = 50 ml`; (4) se usa `Decimal` en Python y `NUMERIC` en PostgreSQL, sin conversión intermedia a coma flotante binaria; (5) las pruebas se ejecutan con datos ficticios y registran valores observados y evidencia.

## Requisitos funcionales

| ID | Requisito | Criterio verificable | HU | Trazabilidad PB |
|---|---|---|---|---|
| RF-I1-01 | Iniciar sesión con credenciales válidas y rechazar credenciales no válidas. | Solo el primer caso crea una sesión autenticada. | HU-I1-01 | PB-020; apoyo PB-002 |
| RF-I1-02 | Proteger las rutas que requieren autenticación. | Una solicitud anónima no obtiene la página protegida. | HU-I1-01 | PB-020; apoyo PB-002 |
| RF-I1-03 | Resolver el perfil autenticado en el servidor y aplicar la política de permisos de I1. | Un perfil permitido accede; uno no autorizado recibe denegación del servidor. | HU-I1-01 | PB-003, PB-020; apoyo PB-002 |
| RF-I1-04 | Consultar un listado de materias primas ficticias persistidas. | El listado procede de PostgreSQL e incluye al menos un registro válido de prueba. | HU-I1-02 | PB-022; apoyo PB-002 |
| RF-I1-05 | Mostrar la unidad base y la presentación comercial configurada con su equivalencia. | La respuesta identifica cantidad, unidad de presentación, equivalencia y unidad base. | HU-I1-02 | PB-007, PB-022; apoyo PB-002 |
| RF-I1-06 | Calcular equivalencias de unidades compatibles con precisión decimal. | Se obtienen exactamente los dos casos definidos en la historia. | HU-I1-02 | PB-007, PB-024; apoyo PB-002 |

## Requisitos no funcionales de I1

| ID | Requisito | Criterio verificable | Trazabilidad |
|---|---|---|---|
| RNF-I1-01 — Control de acceso | La autorización se comprueba en el servidor para cada petición protegida. | Un acceso directo a una ruta protegida se permite o deniega según autenticación y perfil. | PB-003, PB-020 |
| RNF-I1-02 — Precisión | Las cantidades se procesan con `Decimal` y se persisten como `NUMERIC`; no se usa `float` para conversiones de inventario. | Revisión de diseño/código y, al implementar, comparación de los datos persistidos con el resultado esperado. | PB-007, PB-024 |
| RNF-I1-03 — Persistencia | El catálogo consultado procede de PostgreSQL, no de datos estáticos presentados como persistidos. | Comprobación de la consulta a la base de prueba y del registro recuperado. | PB-022; PB-019 como dependencia |
| RNF-I1-04 — Privacidad | Los datos de prueba son ficticios y no contienen datos personales ni información comercial del establecimiento estudiado. | Revisión de los datos y documentos antes de incorporarlos al repositorio. | Restricción transversal aprobada |
| RNF-I1-05 — Trazabilidad | Cada criterio se vincula a una prueba prevista y a una issue técnica. | La matriz de [trazabilidad y calidad](TRAZABILIDAD_Y_CALIDAD_I1.md) conserva identificadores PT-I1; los resultados siguen pendientes. | PB-002, PB-017 |

## Mapeo a pruebas previstas

Los casos están **planificados**, no ejecutados. Se conserva la nomenclatura de [TRAZABILIDAD_Y_CALIDAD_I1.md](TRAZABILIDAD_Y_CALIDAD_I1.md).

| Criterio | Caso | Resultado esperado | Estado |
|---|---|---|---|
| RF-I1-01 / inicio válido | PT-I1-01 | Usuario de prueba autenticado | Planificada |
| RF-I1-01 / credenciales inválidas | PT-I1-02 | Acceso rechazado | Planificada |
| RF-I1-03 / perfil no autorizado | PT-I1-03 | Denegación en servidor | Planificada |
| RF-I1-03 / perfil autorizado | PT-I1-04 | Acceso según matriz I1 | Planificada |
| RF-I1-02 / anónimo | PT-I1-05 | Contenido protegido no expuesto | Planificada |
| RF-I1-04 y RF-I1-05 | PT-I1-06 | Registro ficticio recuperado desde PostgreSQL con unidades | Planificada |
| RF-I1-06 | PT-I1-07 | `0,7 L = 700 ml` | Planificada |
| RF-I1-06 | PT-I1-08 | `0,05 L = 50 ml` | Planificada |
| RNF-I1-02 / persistencia | PT-I1-09 | `NUMERIC` recupera el valor esperado | Planificada |

## Límites y estado

El alcance es parcial respecto de PB-002, PB-003, PB-004, PB-005, PB-007, PB-017 y PB-022; este documento no cierra esos PB. La política de roles se detalla en [MATRIZ_ROLES.md](MATRIZ_ROLES.md); la matriz global de permisos y las operaciones posteriores siguen pendientes. Los criterios describen verificaciones futuras, no resultados observados. El estudiante debe revisar la correspondencia con la propuesta aprobada antes de considerar final esta especificación.

## Fuentes consultadas

- Propuesta definitiva aprobada, 04/11/2026: alcance, control de acceso, catálogo, unidades y entorno tecnológico, pp. 2–4 y 9.
- «Requisitos para el desarrollo práctico de la asignatura», carpeta Materiales del docente: usuarios/perfiles, especificación formal, persistencia y evidencias, pp. 1–2.
- «Single SCRUM», carpeta Materiales del docente.
- [Sprint Backlog de I1](SPRINT_1.md), [aclaraciones docentes contrastadas](CRITERIOS_DOCENTES_2026-11-28.md) y [Product Backlog aprobado](https://github.com/users/agustinleoarriola/projects/1/views/1).

Esta especificación documental no acredita que Django, PostgreSQL o las pruebas de aceptación se hayan ejecutado.