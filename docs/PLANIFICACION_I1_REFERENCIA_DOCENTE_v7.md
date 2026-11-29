> **Calendario vigente para la entrega académica (29/11/2026):** se conserva la **línea base aprobada** en la propuesta definitiva: **Iteración 1: 12–25/11/2026** (catálogos, acceso y persistencia básica); **Iteración 2: 26/11–09/12/2026** (recetas, movimientos y consumos); **Iteración 3: 10–23/12/2026** (automatización, informes y pruebas); verificación integral **07–20/01/2027**. Las fechas **01–14/12/2026** que figuran más abajo proceden de una **alternativa de replanificación posteriormente descartada** y se conservan solo para mantener el historial de decisiones. **No se han completado aún las diez tareas funcionales del Sprint 1 ni se han ejecutado sus pruebas**. Los plazos indicados son los previstos, no periodos de ejecución acreditados. El retraso real se explicará en el Informe #1; no se afirma disponer de prórroga. Se mantienen las dos historias de usuario, las diez issues y la estimación de **30 h** sin cambios.

---

# Planificación de I1 — adaptación a la referencia docente (28/11/2026)

**Estado:** documento complementario de planificación; no es un sprint ejecutado ni una nueva rúbrica. El PDF académico completo se conserva como versión **v7** fuera de GitHub hasta su entrega. Este archivo enlaza el contenido del informe con las issues reales.

## Qué se mantiene

- Propuesta definitiva aprobada y Product Backlog de **48 elementos PB-001…PB-048**, sin cambios.
- Metodología **Single Scrum**; primera iteración académica, sin «Sprint 0» adicional.
- Dos historias de usuario refinadas: **HU-I1-01 (acceso seguro, PB-020)** y **HU-I1-02 (consulta y equivalencias, PB-007 / PB-022 / PB-024)**.
- Las **10 issues #1–#10** actuales y sus **30 horas netas estimadas**.
- Inicio/fin propuestos: **01/12 a 14/12/2026** (14 días naturales); no se declara aprobación de las fechas.
- Nueve casos previstos PT-I1-01…PT-I1-09; **ninguno ejecutado todavía**.

## Desglose técnico (sin duplicar horas)

| Issue | PB | Prioridad del PB | Descripción técnica y evidencia esperada | Horas |
|---|---|---|---|---:|
| [#1](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/1) | PB-002 | P0 | Requisitos de acceso y consulta, criterios y trazabilidad a pruebas | 2 |
| [#2](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/2) | PB-003 | P1 | Matriz mínima de permisos de tres perfiles ficticios | 2 |
| [#3](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/3) | PB-004 | P0 | Arquitectura y límites de la primera versión | 2 |
| [#4](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/4) | PB-005 | P0 | Submodelo inicial con claves, restricciones y unidades | 2 |
| [#5](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/5) | PB-019 | P0 | Django, PostgreSQL, migraciones y entorno reproducible | 5 |
| [#6](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/6) | PB-020 | P0 | Login, sesión y restricciones desde el servidor | 5 |
| [#7](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/7) | PB-017 | P1 | Registro de pruebas, resultados e incidencias de I1 | 2 |
| [#8](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/8) | PB-007 | P0 | Modelo de unidades base/presentación y equivalencias | 3 |
| [#9](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/9) | PB-022 | P1 | Consulta **parcial** del catálogo de productos ficticios | 3 |
| [#10](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/10) | PB-024 | P0 | Conversiones exactas Python Decimal / PostgreSQL NUMERIC | 4 |
| **TOTAL** | | | | **30** |

Las horas compartidas (T1, T3, T4, T5, T7) suman **13**. Trabajo directo HU-I1-01: T2 y T6 = **7**; trabajo directo HU-I1-02: T8, T9, T10 = **10**. Se contabiliza cada issue una sola vez. **No se asignan story points inventados**: el PB aprobado estima estos ítems técnicos con rangos de horas y categorías M/L.

## Dependencias principales
- HU-I1-01 requiere la preparación del entorno (#5), los perfiles (#2) y el submodelo (#4).
- HU-I1-02 requiere entorno (#5), modelo de unidades (#8), consulta parcial (#9) y precisión decimal (#10).
- La conversión se puede verificar aisladamente antes de integrarse, pero la consulta protegida depende de HU-I1-01.
- Para I1 se usarán cuentas y productos ficticios; **no** se completan los CRUD de organización, productos, proveedores o recetas.

## Validación y seguimiento
- HU-I1-01 → PT-I1-01 a PT-I1-05 (login y permisos).
- HU-I1-02 → PT-I1-06 a PT-I1-09 (consulta, equivalencias y persistencia).
- Para artefactos no ejecutables se prevén revisiones de requisitos, roles, arquitectura, modelos y reglas de unidades, sin presentarlas como ejecución de software.
- Cada resultado real se registrará como: `PB → HU → issue → commit → PT → resultado → evidencia → informe`.
- Durante el sprint se propone una revisión individual breve al comenzar cada jornada efectiva; registrar solo reuniones/revisiones realmente efectuadas.

## GitHub Projects y GitHub Issues
- [Product Backlog público (48 elementos)](https://github.com/users/agustinleoarriola/projects/1/views/1)
- [I1 · Núcleo candidato (9 elementos originales)](https://github.com/users/agustinleoarriola/projects/1/views/2)
- [Issues técnicas #1–#10 del sprint](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues)

**Pendiente metodológico:** la vista «I1 · Núcleo candidato» todavía no es una vista exacta de las diez issues refinadas. No afirmar que lo sea. El Product Backlog aprobado no se modificará sin una decisión consciente sobre la presentación de las subtareas.

## Nuevo ejemplo mostrado por el docente
La referencia de 17 capturas se utilizó **solo como modelo de estructura y presentación**, no como fuente de contenido del proyecto. La transcripción reconstruida indica que el profesor valora portada/índice/numeración, fecha visible, descripción específica por tarea y una tabla de dependencias (voluntaria). También observa que 17 páginas pueden ser demasiadas. El informe v7 adopta un formato más compacto: **10 páginas (portada, índice y ocho de cuerpo)**.

**Exigencias oficiales, no inferidas del ejemplo:** objetivo, incremento, fechas, historias seleccionadas, tareas técnicas en horas, enlaces a seguimiento y versionado, informe/vídeo después de ejecutar la iteración y validación demostrable.

**Pendientes para la entrega:** confirmar capacidad horaria real; comprobar la fecha de Informe #1 por la discrepancia en Blackboard; decidir si se necesita una captura nueva de la vista de sprint; revisar los resultados propuestos con el alumno. No añadir ni fingir avances.

## Referencias
- Propuesta definitiva y correcciones aprobadas, Product Backlog v0.6.
- «SCRUM»; «Single SCRUM»; «Sobre la planificación y cierre de las iteraciones»; «Requisitos para el desarrollo práctico»; «Modelo de informe de avance», disponibles en el Drive oficial.
- Dos archivos de referencia aportados el 28/11/2026 (reconstrucción y 17 capturas), no republicados en GitHub.
