> **Calendario vigente para la entrega académica (29/11/2026):** se conserva la **línea base aprobada** en la propuesta definitiva: **Iteración 1: 12–25/11/2026** (catálogos, acceso y persistencia básica); **Iteración 2: 26/11–09/12/2026** (recetas, movimientos y consumos); **Iteración 3: 10–23/12/2026** (automatización, informes y pruebas); verificación integral **07–20/01/2027**. Las fechas **01–14/12/2026** que figuran más abajo proceden de una **alternativa de replanificación posteriormente descartada** y se conservan solo para mantener el historial de decisiones. Al cierre de esta planificación (29/11/2026) aún no se habían completado las diez tareas funcionales ni ejecutado sus pruebas. La verificación posterior, realizada el 30/11/2026, se registra en [RESULTADOS_T7.md](RESULTADOS_T7.md); no se retrodata ni se presenta como trabajo dentro de las fechas previstas. El retraso real se explicará en el Informe #1; no se afirma disponer de prórroga. Se mantienen las dos historias de usuario, las diez issues y la estimación de **30 h** sin cambios.

---

## Evaluación docente de Planificación #1 — 30/11/2026

**Resultado:** APROBADO CON OBS. El profesor Horacio Daniel Kuna considera correctos el contenido, la definición y la configuración de I1. La observación indica que Planificación #1 se presentó el 29/11/2026, aunque el cierre previsto de I1 era el 25/11/2026. Recomienda ajustar las iteraciones siguientes cuando corresponda y reflejar su avance en la herramienta de seguimiento.

La línea base aprobada de I1 (12–25/11/2026) y la de I2 (26/11–09/12/2026) se conservan. La propuesta operativa de I2 (01–09/12/2026; 19 h estimadas) se mantiene como propuesta para revisión y **no se atribuye al profesor una aprobación expresa de esas fechas**. Véase la [retrospectiva y registro de evaluación](RETROSPECTIVA_I1.md).

La evaluación de Planificación #1 no equivale a la aceptación personal de la implementación I1. Las diez issues permanecen abiertas; sus estados en Projects deben reflejar la revisión pendiente y no una finalización aceptada.

# [HISTÓRICO — alternativa de calendario descartada] Iteración 1 — Planificación revisada v4

> **Estado de la línea base a 29/11/2026:** Sprint Backlog propuesto y aún no iniciado en esa fecha. El desarrollo y las pruebas posteriores se documentan en `RESULTADOS_T7.md` y los resultados T5–T10. Esta anotación no modifica la planificación, el alcance ni las fechas aprobadas.

**Periodo de la alternativa histórica:** 1–14/12/2026 (14 días naturales). **Esta alternativa fue descartada y no es el calendario vigente.**
**Capacidad:** 30 horas netas estimadas (15 h/semana, hipótesis de planificación).  
**Metodología:** Single Scrum, desarrollo individual.  
**Product Backlog aprobado:** https://github.com/users/agustinleoarriola/projects/1/views/1

## Sprint Goal
Entregar una primera versión reproducible con Django y PostgreSQL, autenticación y permisos por rol, y consulta inicial de materias primas ficticias con conversiones exactas entre unidades comerciales y unidades base utilizando `Decimal` y `NUMERIC`.

## Historias de usuario del incremento

### HU-I1-01 — Acceso seguro (PB-020)
**Como** integrante autorizado del equipo, **quiero** iniciar sesión y acceder únicamente a funciones permitidas por mi perfil, **para** proteger las operaciones del sistema.

**Criterios de aceptación:**
- Inicio de sesión con credenciales válidas; rechazo de credenciales incorrectas
- Autorización aplicada en el servidor, también al consultar la pantalla protegida
- Pruebas documentadas de acceso autorizado y denegado

### HU-I1-02 — Consulta inicial y equivalencias (PB-007, PB-022 y PB-024)
**Como** responsable, **quiero** consultar materias primas ficticias con su presentación comercial y equivalencia exacta en unidades base, **para** interpretar correctamente cantidades antes de registrar consumos.

**Criterios de aceptación:**
- Al menos un artículo de prueba almacenado y consultable en PostgreSQL
- Conversión exacta `0,7 L = 700 ml` y `0,05 L = 50 ml`
- `Decimal` en Python y `NUMERIC` en PostgreSQL, sin redondeos intermedios
- Pruebas registradas con resultado observado y evidencia

## Sprint Backlog — tareas técnicas, tiempos y trazabilidad

| Tarea | Issue | Product Backlog | Trabajo técnico | Estimación |
|---|---|---|---|---:|
| T1 | #1 | PB-002 | Requisitos y criterios I1 | 2 h |
| T2 | #2 | PB-003 | Roles y permisos iniciales | 2 h |
| T3 | #3 | PB-004 | Arquitectura mínima | 2 h |
| T4 | #4 | PB-005 | Submodelo de datos inicial | 2 h |
| T5 | #5 | PB-019 | Django, PostgreSQL y entorno | 5 h |
| T6 | #6 | PB-020 | Login y autorización en servidor | 5 h |
| T7 | #7 | PB-017 | Pruebas y evidencias de I1 | 2 h |
| T8 | #8 | PB-007 | Modelo de unidades y reglas | 3 h |
| T9 | #9 | PB-022 | Consulta parcial del catálogo | 3 h |
| T10 | #10 | PB-024 | Decimal / NUMERIC y precisión | 4 h |
| **TOTAL** | | | | **30 h** |

**Parcialidad declarada:** PB-002, PB-003, PB-004, PB-005, PB-007, PB-017 y PB-022 son trabajos de alcance más amplio. No se cerrarán los ítems originales del Product Backlog por completar solo la parte propuesta para I1. Los demás ítems únicamente podrán cerrarse tras verificar todos sus criterios.

## Secuencia orientativa

- **1–3 dic:** requisitos y permisos, arquitectura mínima y reglas de unidades
- **4–7 dic:** entorno reproducible, migraciones y submodelo
- **8–12 dic:** autenticación, consulta inicial de catálogo y conversión decimal
- **13–14 dic:** ejecución y registro de pruebas, integración, revisión e incidencias

## Definition of Done del incremento
1. Instalación reproducible, configuración sin secretos y migraciones sobre PostgreSQL
2. Acceso protegido por rol y denegación aplicada en servidor
3. Catálogo de prueba disponible en lectura bajo control de acceso
4. Conversiones exactas de los dos ejemplos y comprobaciones sobre NUMERIC
5. Pruebas ejecutadas y documentadas, incidencias registradas y commits asociados a issues mediante `refs #N`
6. Actualización del estado de las issues únicamente si existen evidencias reales

## Exclusiones I1
No se completa el CRUD de productos, organización, proveedores o recetas. Tampoco se implementa descuento transaccional de inventario, preparación de cócteles, solicitud automática ni reportes. Estos elementos permanecen previstos en el Product Backlog.

## [HISTÓRICO — replanificación de fechas descartada]
Este apartado conserva una propuesta anterior solo por trazabilidad histórica; **no está vigente ni aprobada**. La propuesta definitiva aprobada fechaba I1 del 12 al 25 de noviembre de 2026, I2 del 26/11 al 09/12 e I3 del 10 al 23/12. La alternativa I1 1–14/12 fue descartada y no sustituye esas líneas base. El portafolio vence el **03/02/2027**. Ver [registro de replanificación](CAMBIO_CRONOGRAMA_I1.md).

Blackboard mostraba el 30/11/2026 tanto para Planificación #1 como para Informe #1 + Planificación #2, mientras que el profesor indicó que el segundo se realiza **al finalizar** I1. Confirmar el vencimiento efectivo antes de cerrar el cronograma.

**Accesibilidad para evaluación:** Antes de la entrega se verificará desde una sesión sin iniciar sesión que el repositorio y las diez issues son accesibles públicamente. El Product Backlog aprobado es un tablero distinto y no contiene el desglose técnico de estas diez issues.

## Fuentes## Desarrollo documental de la Planificación #1 (v7)

La [versión ampliada v7](PLANIFICACION_I1_REFERENCIA_DOCENTE_v7.md) documenta la estructura del informe académico (portada, índice, alcance, historias, dependencias, tablas técnicas, horas, pruebas, roles y seguimiento). **No altera las diez issues ni sus estimaciones ni sustituye esta planificación base**. La comparación con el ejemplo mostrado por el profesor sirve solo de referencia de formato y granularidad.

## Aplicación de aclaraciones docentes del 28/11/2026

- **Numeración:** esta es la **primera iteración académica** de Blackboard; no se creará una entrega independiente «Sprint 0».
- **Tipo:** Sprint 1 **mixto** (técnico y funcional); las dos historias mantienen su necesidad/beneficio de usuario.
- **Validación por historia:** consultar la [matriz de trazabilidad y resultados previstos](TRAZABILIDAD_Y_CALIDAD_I1.md). HU-I1-01 → PT-I1-01 a PT-I1-05; HU-I1-02 → PT-I1-06 a PT-I1-09.
- **Calidad de los diseños:** comprobar también la coherencia de requisitos, permisos, arquitectura, submodelo y unidades; las revisiones documentales no equivalen a pruebas de ejecución.
- **Cambios durante el sprint:** no incorporar nuevas historias una vez iniciado; las tareas técnicas imprevistas se documentarán con motivo y efecto. Conservar la planificación base y los resultados reales.
- **Informe de cierre:** al completar esta iteración se presentará un único PDF con resultados, problemas, pruebas y desviaciones, junto con la planificación de I2, más un vídeo accesible de máximo cinco minutos.
- **Soporte académico:** [criterios docentes](CRITERIOS_DOCENTES_2026-11-28.md) y [guía de cierres/final](GUIA_CIERRES_Y_ENTREGA_FINAL.md).


- Propuesta definitiva aprobada (04/11/2026), planificación, p. 10
- Correcciones de la propuesta preliminar, p. 2: precisión de unidades durante I1/I2
- Correcciones del Product Backlog, p. 1: trazabilidad issue↔commit
- «47GIIN - Sobre la planificación y cierre de las iteraciones», p. 1
- Single Scrum y Requisitos para el desarrollo práctico


## Seguimiento de la revisión técnica — 01/12/2026

Tras contrastar los criterios de aceptación de las diez issues de I1 con los artefactos de diseño y la verificación integrada documentada el 30/11, se actualizó su estado en el repositorio. La comprobación complementaria sobre el código del commit `618c31d` reprodujo 29/29 pruebas y 22 migraciones en PostgreSQL 16.2; el flujo HTTP corroboró los permisos y el cierre de sesión. Esta comprobación se realizó con asistencia de ChatGPT Work.

| Grupo | Issues técnicas | Estado | Estimación original |
|---|---|---|---:|
| HU-I1-01 | #2, #6 | Cierre técnico | 7 h |
| HU-I1-02 | #8, #9, #10 | Cierre técnico | 10 h |
| Común | #1, #3, #4, #7 | Cierre técnico | 8 h |
| Común | #5 | Abierta: entorno objetivo y escaneo de secretos pendientes | 5 h |
| Total | 9 cerradas y 1 abierta | 27 de 28 criterios de tarea verificados | 30 h |

Las 25 horas asociadas a tareas cerradas son estimaciones, no esfuerzo real. La revisión no implica aceptación académica, validación operativa por Paradiso Valencia ni cierre de los PB globales. Las fechas base, estimaciones e issues de I2 se mantienen. En la vista Sprint 1 · Planificación se verificó el 01/12/2026 que las nueve tareas cerradas figuran como Done, T5 figura como In Progress y las dos tarjetas de historias permanecen en In Progress hasta resolver el cierre transversal y la aceptación del incremento. Se conservan las 12 entradas y las 30 horas estimadas.

## Cierre de T5 y balance técnico — 01/12/2026

T5 se cerró con los tres criterios satisfechos tras la [verificación de GitHub Actions](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/46703802378) sobre Docker Compose/PostgreSQL 17.12 y el escaneo especializado del código e historial, documentados en [RESULTADOS_T5.md](RESULTADOS_T5.md). El tablero I1, recargado tras el cierre, refleja las diez issues en Done, sin alterar sus estimaciones (7 + 10 + 13 = 30 h). Se han verificado **28/28 criterios de tarea**, y las pruebas de las dos historias PT-I1-01 a PT-I1-09 están superadas. Las dos tarjetas de historias se mantienen In Progress hasta la aceptación final del incremento. No se declaran horas efectivas ni aceptación docente; el cierre del 01/12 ocurrió seis días naturales después del 25/11. El PB original y las siete issues I2 permanecen sin cambios.


## Aceptación y cierre de I1 — 01/12/2026

Tras revisar los diez criterios de las dos historias y la [validación funcional final](VALIDACION_FUNCIONAL_FINAL_I1_2026-12-01.md), se confirmó la aceptación del incremento y se actualizaron las dos tarjetas a Done. La vista Sprint 1 se recargó y verificó: 2 historias y 10 tareas técnicas en Done, 28/28 criterios de tarea y 10/10 criterios de historia verificados, 29/29 pruebas superadas y 30 h de estimación original. La ejecución CI en PostgreSQL 17.12 complementa la comprobación funcional en PostgreSQL 16.2. No se dispone de capturas visuales de la aplicación; no se atribuye aprobación docente ni validación operativa por Paradiso Valencia. Se conserva la desviación de seis días naturales respecto del fin previsto (25/11), sin modificar Product Backlog, estimaciones ni I2.
