# T28 · Auditoría inicial y matriz PT-I3

**Issue:** [#35](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/35) · **HU:** integración común · **estimación original:** 5 h · **línea base I3:** 10–23/12/2026, sin cambios · **rama:** `feature/t28-integrated-validation`, creada desde main en `f9e4a694292411983e551c76eb32592cce3878d8`. El esfuerzo efectivo no está medido. Esta auditoría inicia T28; no cierra la tarea ni la iteración.

## Base auditada

Se revisaron `docs/SPRINT_3.md`, `docs/TRAZABILIDAD_Y_CALIDAD_I3.md`, su Definition of Done propuesta, `RESULTADOS_T18.md`–`RESULTADOS_T27.md`, los módulos de pruebas existentes y los flujos `.github/workflows/verify-i1.yml` y `evidence-i1.yml`.

La Definition of Done requiere criterios obligatorios verificados y documentados; compatibilidad, permisos server-side, aislamiento, exactitud Decimal, transacciones, idempotencia/concurrencia, estados e historial, consultas sin efectos, suite/checks PostgreSQL 17.12, documentación y evidencias reales. Se trata de la propuesta académica del Sprint 3, aplicada como lista de cierre; la auditoría no la presenta como aprobación docente aparte.

El workflow integrado instala en Ubuntu, inicia PostgreSQL 17.12, aplica migraciones, ejecuta `manage.py check`, `makemigrations --check --dry-run` y la suite Django, y conserva recorridos/capturas de T18–T20. El workflow visual prueba la regresión I1; tras T27 incluye también navegación representativa y teclado de los tres perfiles. Los resultados acreditados de PR siguen distinguiéndose de la validación posintegración.

## Matriz de los casos previstos

| Caso y criterio | Pruebas existentes / cobertura acreditada | Pendiente de T28 y evidencia requerida |
|---|---|---|
| **PT-I3-01 · Organización y proveedor**: CRUD, perfiles, aislamiento y baja lógica con referencias. | `apps/access/test_organizations.py`, `apps/catalog/test_suppliers.py`, `test_replenishment.py`; T18–T20 aceptadas. Navegación T27 por perfiles. | Recorrido integrado desde organización a proveedor y sus referencias; conservar URLs directas denegadas. |
| **PT-I3-02 · Compatibilidad**: migración limpia y datos I1/I2; proveedor opcional nulo y conversiones conservadas. | `apps/access/test_t18_migration_compatibility.py`, `apps/catalog/test_supplier_migration.py`, migraciones y regresión PostgreSQL. | Confirmar en la pasada final la base limpia y las pruebas de preservación de relaciones históricas. |
| **PT-I3-03 · Umbrales**: mayor, igual y justo inferior; solo inferior genera necesidad; excluir inactivos/sin configuración válida. | `apps/catalog/test_replenishment.py`, `apps/replenishment/test_automatic.py`, `apps/inventory/test_low_stock.py`; fronteras y exclusiones cubiertas. | Revalidación integrada de los tres comportamientos en flujos de consumo y reportes. |
| **PT-I3-04 · Configuración**: validar objetivo, estado, compatibilidad y representabilidad sin escrituras parciales. | `apps/catalog/test_replenishment.py`; T20 aceptada. | Repetir migraciones/checks y verificar la configuración disponible desde la navegación. |
| **PT-I3-05 · Paquetes**: déficit exacto/no exacto, múltiplo superior con Decimal sin float. | `apps/replenishment/test_automatic.py`; T22 aceptada en PostgreSQL. | Evidencia integrada final del cálculo y unidades; sin duplicar pruebas unitarias ya aprobadas. |
| **PT-I3-06 · Consumo confirmado**: rollback conjunto; excluir rechazo, replay y movimientos ajenos. | `apps/preparations/tests.py`, `apps/replenishment/test_automatic.py`; atomicidad/idempotencia aceptadas en T22. | Reconfirmar en suite completa y conservar resultado de fallo/rollback. |
| **PT-I3-07 · Unicidad, idempotencia y concurrencia**: como máximo una Pendiente ante consumos simultáneos. | `PreparationConcurrencyTests`, `AutomaticTests`; conexiones PostgreSQL independientes en T21/T22. | Conservar evidencia de concurrencia en la entrega integrada y revisar que el reporte no altera esa propiedad. |
| **PT-I3-08 · Evolución Pendiente**: cantidades anterior/nueva, actor, fecha, origen y eventos. | `apps/replenishment/test_automatic.py`, pruebas de historial de T21/T22; T23 añade revisión. | Revisión integral de trazabilidad y evidencia persistida, sin crear eventos por cambios iguales. |
| **PT-I3-09 · Estados y aprobación**: transiciones/permisos, aprobada inmutable y alerta trazable. | `apps/replenishment/test_reviews.py`, `test_automatic.py`; T23 aceptada. | Verificar navegación al flujo de revisión y acceso por perfil; cubrir consulta de alerta sin repetir cantidades autorizadas. |
| **PT-I3-10 · Informe de movimientos**: filtros, fecha inclusiva, signos/unidades/referencias, permisos, aislamiento y solo lectura. | `apps/inventory/test_report.py`; T24 aceptada, incluye fechas inválidas/invertidas y dos materias. | **Pendiente explícito:** Playwright específico de T24 y captura auténtica del informe filtrado; comparar contenido y ausencia de efectos. |
| **PT-I3-11 · Stock bajo e indicador**: misma selección/conteo, igualdad excluida y configuración válida. | `apps/inventory/test_low_stock.py` cubre reporte/indicador, coincidencia, materias externas y consistencia Repeatable Read; T25/T26 aceptadas. | **Pendiente explícito:** Playwright de informe e indicador, captura de resultados y navegación visible para perfiles autorizados. |
| **PT-I3-12 · Autorización y aislamiento**: GET/POST directos y filtros manipulados por organización/rol. | Pruebas de rutas en Access, Catalog, Replenishment e Inventory; T27 comprueba menú visible/oculto, denegación directa y contexto. | Recorrido completo con Responsable, Administración y Bartender; validar que enlaces ocultos no sustituyen denegación server-side. |
| **PT-I3-13 · Integridad histórica**: bajas lógicas, referencias/eventos conservados y consultas sin mutar libro/saldos/solicitudes. | T18–T23 prueban historial y referencias; T24–T26, lecturas sin efectos; T25 compara snapshots con `RequestEvent`. | Comparación final de movimientos, saldos, solicitudes, eventos y alertas antes/después de consultar los informes. |
| **PT-I3-14 · Regresión y entrega**: I1/I2/I3, migración limpia/existente, checks, PostgreSQL 17.12, instalación y evidencias. | Suite CI integrada, regresión visual y análisis de SonarCloud; postintegración T27: run 49711383955, 192/192. | Ejecutar/confirmar el ciclo integrado final en main de T28, recopilar evidencias por módulo y registrar commit/entorno/comandos. |

La cobertura descrita es la de pruebas existentes por incremento, no una declaración de que los 14 escenarios integrales ya se hayan ejecutado como un único recorrido. El run posintegración de T27 constituye una línea base integrada reciente, no el cierre de T28.

## Hallazgos documentales y de calidad

- La trazabilidad conserva los 14 IDs, pero su cabecera/estado todavía describe T18 como en curso y algunos párrafos tempranos dicen que los PT no se han ejecutado. Esos estados históricos deben reconciliarse sin borrar el historial ni afirmar que una verificación aislada completa un PT integral.
- `SPRINT_3.md` conserva la línea base 10–23/12/2026, las 38 h estimadas y T28 en 5 h. El Product Backlog sigue siendo de 48 elementos; esta tarea no lo reestima.
- La evaluación docente del 10/12/2026 fue **APROBADO** y pidió estilos mejores y navegación integrada. T27 respondió con plantilla/CSS comunes, navegación nombrada y por perfil, foco/teclado y contexto organizativo; T28 debe acreditar visual y funcionalmente los módulos, no rehacer el diseño.
- La clave de la incidencia histórica de accesibilidad asociada a T18 no aparece en los resultados disponibles; no se puede afirmar que esté cerrada por clave. T24 registra además una incidencia nueva de SonarCloud cuya regla/ubicación no se identificó. Ambas requieren investigación explícita.
- T18 registró nueve mejoras no bloqueantes: accesibilidad, ruta de plantilla repetida y siete observaciones del guion Playwright; algunas se trataron en T27, pero se debe contrastar el estado restante contra el análisis real. SonarCloud reportó 0,0 % de cobertura de código nuevo; la configuración/interpretación de cobertura permanece en seguimiento.
- La revisión visual completa queda limitada por los flujos actuales: no existe aún un escenario Playwright dedicado para los informes T24/T25/T26. T28 debe añadir únicamente la infraestructura de evidencia necesaria, sin modificar funcionalidades.

## Validación de cierre T27

T27 se integró en main mediante merge commit `f9e4a694292411983e551c76eb32592cce3878d8`. CI posintegración [49711383955](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49711383955) pasó **192/192 pruebas en PostgreSQL 17.12 (34,079 s)**; `Django check` no encontró incidencias y `makemigrations --check --dry-run` informó que no había cambios. Regresión visual [49711383966](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49711383966) satisfactoria, artefacto [16959661620](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49711383966/artifacts/16959661620). El run integrado publicó también T18 [16958869526](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49711383955/artifacts/16958869526), T19 [16960516261](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49711383955/artifacts/16960516261) y T20 [16959413398](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49711383955/artifacts/16959413398). SonarCloud aprobó el Quality Gate en la PR #47 antes de integrar; no se afirma un análisis Sonar posintegración. Issue #34 cerrada tras los checks satisfactorios. Se conserva la estimación original T27 de 2 h; no se registran horas reales.

T28 queda abierta para revisión independiente de esta auditoría. No se declaran cerrados los 14 PT, la tarea ni la iteración.


## Actualización de Fase C · 16/12/2026

La revisión independiente de la auditoría inicial fue favorable. Agustín confirmó que el check SonarCloud posintegración [153132721517](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/153132721517) terminó con éxito; queda añadido también a [RESULTADOS_T27.md](RESULTADOS_T27.md).

Se ejecutó la matriz funcional sobre el commit de pruebas [d35945a](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/d35945a6b2ae38526745010476f1b4d42b315e7d): [CI 49714409409](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49714409409), 194/194 pruebas PostgreSQL 17.12, Django check limpio y sin migraciones pendientes. La prueba del informe real con dos conexiones, las prioridades y el estado bajo sin solicitud pasan; el detalle por PT, pruebas y límites está en [RESULTADOS_T28.md](RESULTADOS_T28.md).

La acción visual I1 se activó por el filtro automático de cambios de `apps/**` y falló en el foco del enlace “Saltar al contenido” ([49714409485](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49714409485)). No se inició ni se repitió la fase visual específica. La captura Playwright del informe T24/T25/T26, los recorridos integrados por perfil y el análisis de incidencias históricas de SonarCloud siguen pendientes para esa fase. T28 e I3 permanecen abiertos.

## Fase D · Estado de la matriz visual integrada

Esta actualización sustituye el estado “pendiente de fase visual” escrito al cierre de Fase C. La tabla de 14 PT-I3 y su cobertura anterior se conserva íntegra; el detalle cuantitativo, los límites y los enlaces están en [RESULTADOS_T28.md](RESULTADOS_T28.md).

- **Regresión y accesibilidad:** el fallo 49714409485 se debía a que la prueba enviaba Tab después de dejar el foco en “Inicio”. La prueba ahora espera la carga y reinicia el origen de foco; mantiene las aserciones de foco del enlace de salto y de main. [Run satisfactorio 49716573121](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49716573121).
- **Suite integrada:** [run 49718751903](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49718751903), 194/194 pruebas en PostgreSQL 17.12, 37,463 s; Django check limpio y sin migraciones pendientes. También pasó Playwright T18–T20.
- **Flujo I3 visual:** [run 49718751868](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49718751868), artefacto original [evidencias-t28-12](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49718751868/artifacts/16962694840). Recorre configuración, consumo por Bartender, solicitud y alerta revisadas por Responsable, informes T24/T25 y el indicador T26. La Administración accede a lectura y no ve controles de escritura; se comprueban tres denegaciones 403 al Bartender.
- **Cobertura visual incremental:** PT-I3-03/06/09 verifican el cruce del mínimo, consumo confirmado, estado, historial y alerta; PT-I3-10/11 comprueban informe filtrado, stock e indicador coincidente; PT-I3-13/14 comprueban perfiles y presentación adaptable. PT-I3-01/02/04/05/07/08/12 conservan sus pruebas de regresión de la suite y sus evidencias previas; el recorrido visual no se presenta como sustituto de sus pruebas de dominio/concurrencia.
- La comparación pre-T27 se hizo sobre el commit T26 d28d15534498572021d02c0a6151418440cbe2af; ambas versiones usaron datos sintéticos en una base efímera. Se capturaron escritorio y móvil antes/después, sin retoque.

T28 permanece abierta. Fase E no iniciada; T28 e I3 no se integran ni se cierran con este resultado.


## Actualización de Fase E · Accesibilidad, cobertura y calidad

La revisión de Fase E conserva la matriz de 14 PT-I3 anterior y añade evidencia para PT-I3-10/11/12/14. En el commit probado [9eea642](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/9eea642d6e2fca9b89dde47efaf7ec9e62248360), la suite pasó 194/194 en PostgreSQL 17.12; Django check, makemigrations --check --dry-run, Playwright T18–T20 y la regresión visual I1 pasaron. El recorrido T28 con CSS servido generó capturas escritorio/móvil antes y después de T27 en el artefacto 16997629491.

- **PT-I3-10/11:** los informes de movimiento, stock bajo e indicador se recorrieron con la interfaz y figuran en las capturas finales. La consulta T25 continúa cubierta por las pruebas existentes de consistencia y solo lectura.
- **PT-I3-12/14:** la regresión de navegador comprobó que la hoja compartida se sirve y carga, navegación/foco por teclado y acceso a módulos por perfil. T18 verifica viewport, main, encabezado y etiquetas de formulario. La suite y recorrido integrado conservan las comprobaciones server-side.
- **Accesibilidad:** anotación T18 AaJcohru7mhT4IzxbDfF en organization_form.html sobre el anuncio de estado; se usa output aria-live y Playwright lo verifica. No se asigna regla Sonar porque la evidencia de esta anotación no permite identificarla fiablemente. Separadamente, la regla python:S3752 en organization_list y organization_detail era sobre limitar métodos HTTP; ambas vistas se restringieron a GET/HEAD. La accesibilidad se verificó con foco/salto, semántica y contraste; no se declara cierre global por clave.
- **Mantenibilidad:** incidencia T24 S3776 AaJvyL7IbOyaJPKosJI3 de complejidad de movement_report refactorizada con helpers; se conservaron filtros y errores cubiertos por apps/inventory/test_report.py. También se resolvieron los hallazgos identificados de literales duplicados, variable y excepciones de T18.
- **Cobertura:** coverage.py registró 95 % de sentencias en apps y config; los archivos completos apps/access/views.py e apps/inventory/views.py informan 96 % y 100 %. SonarCloud sigue en análisis automático: su métrica de código nuevo permanece en 0,0 % porque ese modo no importa reportes. El XML se genera y se conserva; cambiar a CI basado en scanner requiere acceso de administración de SonarCloud y configuración de secreto, y queda como limitación explícita.
- El análisis SonarCloud de PR #48 pasó Quality Gate con 0 incidencias nuevas, 0 aceptadas y 0 Security Hotspots. Las claves citadas se identifican a partir de sus anotaciones históricas; no se declara un cierre global por clave antes de integrar.

Se corrigió además el entorno de evidencia, que no servía estáticos con DJANGO_DEBUG=false; los servidores efímeros usan runserver --insecure y comprueban la carga de CSS. Es un cambio exclusivo de los workflows de prueba. No se alteró configuración de producción, reglas de negocio, permisos ni datos.

Los resultados completos, links y límites están en [RESULTADOS_T28.md](RESULTADOS_T28.md). T28 permanece abierta; fase F no iniciada ni I3 cerrada.


## Reconciliación de la matriz tras Fase F

La matriz inicial sigue conservada como registro de trabajo. Los pendientes visuales de PT-I3-10 y PT-I3-11 quedan cubiertos por el recorrido T28: informe de movimientos filtrado, stock bajo e indicador en pantallas escritorio/móvil con CSS servido y enlaces de navegación. La limitación de importación de cobertura de SonarCloud y el estado de hallazgos históricos se describen en RESULTADOS_T28.md. La tabla de resultados final por cada PT-I3, con commit y prueba específica, está en RESULTADOS_I3.md.


## Fase F · matriz reconciliada con evidencia final

Las siguientes evidencias se ejecutaron sobre el árbol 6ca5b2f3, cuyo código funcional corresponde a 9eea642. La tabla de detalle por prueba y límite está en [RESULTADOS_I3.md](RESULTADOS_I3.md).

| PT-I3 | Estado de cobertura documentado al cierre técnico |
|---|---|
| PT-I3-01 | Suite de organización/proveedor y permisos; T18/T19 aceptadas, Playwright de perfiles. |
| PT-I3-02 | PostgreSQL nuevo, migraciones y pruebas de compatibilidad de datos sintéticos I1/I2; sin dump real. |
| PT-I3-03 | Límites y generación/consulta por saldo; configuración inválida/suspendida/inactiva excluida. |
| PT-I3-04 | Configuración completa, compatibilidad dimensional y validación de persistencia. |
| PT-I3-05 | Conversión Decimal y redondeo de paquetes cubiertos en la suite integrada. |
| PT-I3-06 | Atomicidad, rollback e idempotencia de preparación/reposición cubiertos. |
| PT-I3-07 | Concurrencia PostgreSQL independiente, incluida unicidad y lectura consistente. |
| PT-I3-08 | Historial de cantidades, actores y referencias de consumo cubierto por suite. |
| PT-I3-09 | Transiciones, permisos, alertas y revisión operativa cubiertos; flujo visible en T28. |
| PT-I3-10 | Filtros de movimientos cubiertos por tests y captura Playwright filtrada escritorio/móvil. |
| PT-I3-11 | Informe/indicador coinciden y permanecen sin efectos; captura de ambos en escritorio/móvil. |
| PT-I3-12 | Server-side y perfiles cubiertos; Playwright I1/I3 y denegación a Bartender. |
| PT-I3-13 | Historial/referencias y comparación sin efectos sobre movimiento/saldo/solicitud/eventos/alertas. |
| PT-I3-14 | 194/194 PostgreSQL, migraciones/check, regresiones de navegador y SonarCloud. |

[CI 49799772696](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49799772696), [Playwright I1 49799772750](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49799772750), [escenario visual integrado 49799772783](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49799772783), [Sonar 153428939116](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/153428939116). La auditoría inicial y sus estados previos se conservan como fotografías históricas; esta sección los reconcilia sin borrar sus fechas.

La comparación visual pre/post T27 usa el commit de código previo d28d15534498572021d02c0a6151418440cbe2af y el script del workflow; no sustituye capturas de la aplicación real ni se afirma pixel-diff automatizado.
