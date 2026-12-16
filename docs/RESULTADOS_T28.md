# T28 · Resultados de Fase C — Validación funcional y concurrencia

**Rama:** `feature/t28-integrated-validation` · **commit de pruebas:** `d35945a6b2ae38526745010476f1b4d42b315e7d`. **Entorno CI:** Ubuntu 24.04, Python 3.12.14, Django 5.2.19, PostgreSQL 17.12. Estimación original de T28: 5 h; esfuerzo efectivo no medido. Esta fase no cierra T28 ni I3.

## Ejecución

La [CI integrada 49714409409](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49714409409) terminó satisfactoriamente: **194/194 pruebas en 41,183 s**. Ejecutó migraciones, `Django check` sin incidencias y `makemigrations --check --dry-run` sin cambios pendientes. La suite contiene las 192 pruebas previas y dos nuevas comprobaciones T28; se preservaron las pruebas T25 de solicitudes rechazadas y de acceso/aislamiento.

El run corresponde al commit de código indicado. Los commits documentales posteriores no alteran las pruebas.

## Correcciones de cobertura T25

- `test_no_request_and_request_priority` ahora configura una materia activa bajo mínimo sin solicitud y comprueba que la fila aparece con `request is None`. Comprueba asimismo que saldo 5.000 ml con mínimo 4.500 ml queda excluido.
- `test_status_priority_and_latest_rejected_are_deterministic` crea consumos y solicitudes con `register_preparation`, `create_request` y `review_request`. Demuestra una sola fila por materia, selección de la Rechazada más reciente si no hay otros estados, prioridad de Pendiente sobre solicitudes terminales, selección de la Aprobada más reciente y prioridad de Aprobada sobre una Rechazada posterior. Conserva eventos de cada transición.
- `test_administration_external_exclusion_and_read_only` compara snapshots completos de movimientos, solicitudes, eventos, alertas y saldos antes/después de leer con Responsable y Administración. Parte de datos persistidos, incluyendo una solicitud Aprobada, sus eventos y una alerta; también comprueba una materia externa configurada y bajo mínimo, Bartender denegado y aislamiento 404.

### Consistencia concurrente del informe real

`test_report_snapshot_stays_consistent_during_concurrent_write` ejecuta la vista real mediante Django Client. Dos hilos identifican conexiones PostgreSQL independientes con distintos `pg_backend_pid()`. La lectura establece su snapshot Repeatable Read y calcula el saldo; entonces, otra conexión, mediante servicios autorizados, modifica la configuración, registra un movimiento y crea una solicitud con su evento antes de que la vista consulte la solicitud relacionada.

La respuesta conserva un único estado coherente anterior a la escritura (mínimo 1.000, saldo 999, sin solicitud); al terminar, la base refleja el estado nuevo (mínimo 999, saldo 1.000 y solicitud persistida). La prueba SQL de aislamiento anterior se conserva y no se presenta como sustituto de esta prueba del endpoint.

## Matriz de los 14 casos PT-I3

La suite completa pasó sobre el mismo commit y entorno descritos arriba. El resultado valida sus comprobaciones automatizadas existentes; no equivale por sí solo a un único recorrido visual integral.

| Caso | Pruebas ejecutadas | Resultado y límite restante |
|---|---|---|
| PT-I3-01 · CRUD organización/proveedor, permisos, aislamiento y referencias | `test_organizations.py`, `test_suppliers.py`, `test_replenishment.py` | Suite satisfactoria; pruebas directas por módulos. Recorrido visual global pendiente. |
| PT-I3-02 · Migración limpia y compatibilidad I1/I2; proveedor opcional | `test_t18_migration_compatibility.py`, `test_supplier_migration.py`, migración CI | Satisfactorio en instalación limpia y pruebas de preservación. No se modifican datos reales externos. |
| PT-I3-03 · Umbrales, exclusiones y necesidad estricta | `test_replenishment.py`, `test_automatic.py`, `test_low_stock.py` | Satisfactorias; incluyen límites, no configuradas/suspendidas/inactivas y bajo mínimo sin solicitud. |
| PT-I3-04 · Validez de configuración, compatibilidad y representabilidad | `test_replenishment.py` | Suite satisfactoria; validaciones y no persistencia de configuración inválida. |
| PT-I3-05 · Redondeo por presentación usando Decimal | `test_automatic.py`, `apps.units.tests` | Satisfactorias por regresión; sin conversión float. |
| PT-I3-06 · Consumo confirmado, replay y rollback conjunto | `preparations/tests.py`, `test_automatic.py` | Satisfactorias por regresión, incluidos rechazos, replays y fallos transaccionales. |
| PT-I3-07 · Unicidad, idempotencia y concurrencia de consumos | `PreparationConcurrencyTests`, `test_automatic.py` | Satisfactorias mediante conexiones PostgreSQL independientes. |
| PT-I3-08 · Cantidad Pendiente e historial auditable | `RequestTests`, `test_automatic.py` | Satisfactorias; eventos conservan anteriores/nuevos, actor y consumo origen. |
| PT-I3-09 · Estados, revisión, aprobación inmutable y alertas | `test_reviews.py`, `RequestTests`, `test_automatic.py` | Satisfactorias por regresión; se conserva distinción entre aprobado y alerta. |
| PT-I3-10 · Informe de movimientos | `apps/inventory/test_report.py` | Filtros, fechas, permisos, aislamiento y solo lectura pasan. Playwright y captura específica siguen para Fase visual. |
| PT-I3-11 · Informe de stock bajo e indicador | `test_low_stock.py` | Límites, consistencia real concurrente, prioridades, coincidencia indicador/informe y lectura sin efectos pasan. Playwright/capturas pendientes. |
| PT-I3-12 · Autorización server-side y aislamiento | Pruebas de rutas de Access, Catalog, Replenishment e Inventory | Suite satisfactoria para GET/POST, perfiles, organización y filtros; el menú no sustituye controles de servidor. |
| PT-I3-13 · Integridad histórica y consultas sin efectos | `test_organizations.py`, `RequestTests`, nuevas/previas pruebas de `test_low_stock.py` | Satisfactorias; snapshots no cambian movimientos, saldos, solicitudes, eventos ni alertas. |
| PT-I3-14 · Regresión, migraciones, checks y PostgreSQL | Todas las 194 pruebas; checks de CI | 194/194, Django check limpio y sin migraciones pendientes en PostgreSQL 17.12. La validación visual integral permanece pendiente. |

## Incidencias y límites

El [check posintegración de SonarCloud 153132721517](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/153132721517) fue confirmado satisfactorio por Agustín para el merge de T27. Esta fase no ejecutó un análisis Sonar nuevo en la rama T28.

El workflow visual I1 se inició automáticamente por el filtro de rutas al cambiar `apps/inventory/test_low_stock.py`: [run 49714409485](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49714409485) falló en “Saltar al contenido” (`to_be_focused`, elemento no enfocado/encontrado). No se cambió la interfaz ni se repitió esta comprobación: la revisión y las evidencias visuales específicas corresponden a la siguiente fase, según la instrucción de no iniciarla aquí. No se considera evidencia funcional fallida de T25 ni se declara resuelta la incidencia.

Las capturas auténticas del informe de movimientos (T24), stock bajo (T25) e indicador (T26), el recorrido visual integrado por perfil y la investigación de las incidencias históricas de SonarCloud siguen pendientes. T28 e I3 permanecen abiertos; no se integró ningún cambio de T28.


## Fase D · Validación visual integrada

Esta sección actualiza las anotaciones anteriores que dejaban la fase visual pendiente. T28 sigue abierta; no se inicia la fase E ni se cierra I3.

### Regresión del skip link

El [run 49714409485](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49714409485) mostraba que, tras hacer clic en “Inicio”, el foco seguía sobre ese enlace y Tab no enfocaba .skip-link. Era un origen de foco incorrecto en el orden de la prueba, no un fallo del enlace accesible: se espera la carga, se limpia el foco previo y se conservan las dos aserciones (.skip-link recibe foco con Tab y Enter lleva el foco a #main-content). La regresión pasó en [49716573121](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49716573121).

### Validación integrada

La [suite PostgreSQL 17.12 y regresiones Playwright](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49718751903) pasó **194/194 pruebas en 37,463 s**. Django check no detectó incidencias y makemigrations --check --dry-run no encontró cambios. También pasaron los recorridos T18–T20. El recorrido I1 de autenticación, navegación y foco pasó en el run de regresión visual anterior; el recorrido I2/I3 de preparación y reposición se ejecutó en la batería integrada T28.

El [recorrido integrado y las capturas](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49718751868) corresponden al commit b5680cf883b4703321353d1990ee2c31d189a7a7, con datos sintéticos en PostgreSQL. Recorre por interfaz la configuración (mínimo 1.980 ml, objetivo 2.000 ml, presentación de 700 ml), 11 preparaciones de Bartender, revisión de Responsable e historial/alerta, informe filtrado, stock bajo e indicador. Se verificaron 1.930 ml tras el primer consumo; 1.230 ml al final; solicitud Aprobada de 700 ml; alerta adicional de 700 ml revisada; 12 movimientos filtrados (un movimiento inicial y 11 consumos), una fila de stock bajo y valor de indicador 1. Administración recorrió sus pantallas de consulta sin acciones de escritura; se verificaron tres denegaciones 403 al Bartender.

### Comparación y evidencias

Se conservaron **13 capturas PNG originales, sin retoque**, en el artefacto [evidencias-t28-12 (ZIP)](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49718751868/artifacts/16962694840), disponible hasta el 16/03/2027. Incluye los informes de movimientos, stock bajo e indicador en escritorio (1365×900) y móvil (390×844), antes y después de T27, y la pantalla posterior de historial/alerta.

La comparación anterior usa la instalación aislada del commit T26 previo a T27 [d28d15534498572021d02c0a6151418440cbe2af](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/d28d15534498572021d02c0a6151418440cbe2af); la posterior usa el commit T28 indicado arriba. Ambos servidores accedieron al mismo conjunto de datos sintéticos en una base efímera. resultados.json dentro del artefacto conserva commit, cantidades, perfiles, número de filas y lista de capturas. No se modificaron funcionalidades ni permisos de producción.


## Fase E · Accesibilidad, cobertura y SonarCloud

**Commit funcional y pruebas:** [9eea642d6e2fca9b89dde47efaf7ec9e62248360](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/9eea642d6e2fca9b89dde47efaf7ec9e62248360). La estimación de T28 (5 h) y la línea base se conservan; el esfuerzo efectivo no está medido.

### Validación acreditada

- [CI integrada 49794527838](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49794527838): **194/194 pruebas** en PostgreSQL 17.12, 63,063 s; migraciones aplicadas, Django check sin incidencias y makemigrations --check --dry-run sin cambios. Playwright T18–T20 también pasó.
- [Regresión visual I1 49794527833](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49794527833): satisfactoria, artefacto [16996812227](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49794527833/artifacts/16996812227). El navegador recibió el CSS; se verificaron salto por teclado, enlace enfocado visible y destino con contorno visible.
- [Recorrido integrado T28 49794527710](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49794527710): satisfactorio; conserva el escenario con datos sintéticos, permisos por perfil y capturas auténticas.
- SonarCloud en [PR #48 / check 153410738289](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/153410738289): Quality Gate aprobado, 0 incidencias nuevas, 0 aceptadas y 0 Security Hotspots. El análisis actual sigue informando 0,0 % de cobertura de código nuevo; no es una medición de cobertura importada.

### Accesibilidad e incidencias históricas

La anotación de accesibilidad T18 del [run 148761881520](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/148761881520), clave AaJcohru7mhT4IzxbDfF, apunta al anuncio de estado de organization_form.html. Se sustituyó role=status por output aria-live=polite y Playwright verifica el elemento. La evidencia disponible no identifica de forma fiable la regla Sonar asociada a esta anotación; no se le asigna un número de regla ni se afirma su cierre global por clave. Es un hallazgo distinto del S3752 de métodos HTTP descrito abajo.

El análisis T24 del [check de PR #44](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/pull/44/checks) identificó S3776, clave AaJvyL7IbOyaJPKosJI3, por complejidad cognitiva de movement_report (21). La función delega ahora fechas y período a helpers; mantiene autorización, aislamiento, límites Europe/Madrid y errores 400. La suite T24 y la integrada pasan.

El run T18 identificó siete asuntos de mantenibilidad concretos: plantilla repetida en apps/access/views.py (AaJcoht37mhT4IzxbDfG), rutas/cadenas duplicadas, variable User y excepciones redundantes en t18_browser_evidence.py (AaJc-FdoCIV3TyrxuoMV, AaJc-FdoCIV3TyrxuoMW, AaJc-FdoCIV3TyrxuoMS, AaJc-FdoCIV3TyrxuoMT, AaJc-FdoCIV3TyrxuoMU, AaJc-FdoCIV3TyrxuoMY, AaJc-FdoCIV3TyrxuoMX). Se añadieron constantes con valores, se renombró la variable y se simplificó la captura de excepciones. El check de PR actual registra 0 problemas nuevos. Esto verifica el código de la rama; no se afirma un cambio de estado global de cada clave antes de integrar.

La comprobación Playwright mostró que los jobs anteriores ejecutaban Django con DJANGO_DEBUG=false y no servían los estáticos. Por eso las capturas previas no ejercitaban la hoja visual. Los servidores efímeros de CI ahora usan runserver --insecure; la verificación comprueba HTTP 200 para /static/access/site.css y que el navegador la cargó. No se modificó configuración de producción. Se añadió main:focus con contorno. Por teclado, Playwright comprueba que el enlace de salto aparece dentro del viewport y que su destino mantiene foco visible. T18 prueba además meta viewport, un main, encabezado principal y etiquetas asociadas a controles.

Contraste de los tokens CSS revisados con fórmula WCAG: texto principal/blanco 16,20:1; texto secundario/blanco 5,96:1; enlaces verdes/blanco 8,05:1; blanco/fondo verde oscuro 11,11:1; encabezado de tabla 10,42:1. El foco dorado/blanco es 4,18:1 (contorno no textual; supera 3:1). Las evidencias nuevas incluyen escritorio y móvil; se conservan los PNG originales sin retoques. No se hizo evaluación con lector de pantalla físico ni se declara certificación completa de accesibilidad.

### Cobertura Python e importación en SonarCloud

Se añadió coverage.py 7.17.2, cobertura de ramas y relative_files=True para apps y config. El pipeline ejecutó la misma suite instrumentada, imprimió el resumen y generó Cobertura XML en coverage.xml. El artefacto [cobertura-python-136, ID 16998046500](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49794527838/artifacts/16998046500) conserva el XML (12.028 bytes; disponible hasta 15/01/2027). sonar-project.properties declara sonar.python.coverage.reportPaths=coverage.xml. El reporte usa rutas desde la raíz como apps/access/views.py y apps/inventory/views.py, que coinciden con los archivos del árbol analizado.

| Medición | Resultado |
|---|---:|
| Cobertura conjunta de sentencias y ramas en apps y config | 95 % (4.913 sentencias; 172 no cubiertas; 622 ramas; 94 parciales) |
| apps/access/views.py, archivo completo | 96 % |
| apps/inventory/views.py, archivo completo | 100 % |
| SonarCloud “Coverage on New Code” | 0,0 %; el informe aún no se importa en el método actual |

Los dos porcentajes por archivo son cobertura de archivos completos, no una métrica exclusiva de líneas añadidas. SonarCloud informa que este proyecto usa análisis automático; su documentación establece que la importación de cobertura no está disponible en ese modo. El property y el informe quedan preparados, pero para publicar cobertura en Sonar hace falta que una persona con permisos de proyecto cambie a análisis CI, desactive el automático y configure el secreto de scanner. No se ejecutó un scanner CI en paralelo porque SonarCloud indica que ambos métodos no deben coexistir. La cobertura de código nuevo sigue pendiente de esa configuración; no se afirma que 0,0 % sea cobertura efectiva. [Documentación de cobertura SonarCloud](https://docs.sonarsource.com/sonarqube-cloud/analyzing-source-code/test-coverage/overview) · [Análisis CI y automático](https://docs.sonarsource.com/sonarqube-cloud/analyzing-source-code/ci-based-analysis/overview-of-integrated-cis).

### Evidencia visual final

El [run visual integrado 49794527710](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49794527710) generó capturas auténticas comparables en [evidencias-t28-17, artefacto 16997629491](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49794527710/artifacts/16997629491), disponible hasta el 16/03/2027. Incluye los tres informes e indicador en escritorio y móvil, antes y después de T27. El JSON del run confirma: saldo tras primer consumo 1.930 ml; saldo final 1.230 ml; solicitud aprobada de 700 ml; alerta adicional de 700 ml revisada; 12 movimientos, una fila de stock bajo, indicador 1, dos eventos y tres denegaciones server-side al Bartender. Los datos son sintéticos. Se conserva además el artefacto original de Fase D [16962694840](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49718751868/artifacts/16962694840).

T28 y la PR #48 permanecen abiertas; Fase F no iniciada, sin integración ni cierre de I3.


# Fase F — Regresión final y documentación de I3 · 16/12/2026

**Rama/PR:** feature/t28-integrated-validation, [PR #48](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/pull/48), abierta para aceptación independiente.  
**Código candidato:** 9eea642d6e2fca9b89dde47efaf7ec9e62248360.  
**Commit final de validación documental y workflows:** 6ca5b2f3a84e9b972c4b1dd0fb35e459ce6f6ed4 (sin cambios funcionales). La CI se ejecutó en este árbol; la versión de aplicación es la del commit de código anterior. La rama parte del main de T27 f9e4a694292411983e551c76eb32592cce3878d8.

## Validación reproducible

La [CI integrada 49799772696](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49799772696) realizó instalación limpia en Ubuntu 24.04, Python 3.12.14 y PostgreSQL **17.12**, creó una base vacía, aplicó todas las migraciones, ejecutó Django check y makemigrations --check --dry-run, y corrió la suite instrumentada con coverage.py. Resultado: **194/194 pruebas en 42,668 s**, Django check sin incidencias y ninguna migración pendiente. Las pruebas de migración/compatibilidad cubren estructuras y registros ficticios previos de I1/I2; no se importó ni migró una base real de negocio.

El run publicó coverage.xml y el resumen completo en el artefacto [cobertura-python-137, ID 16999946873](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49799772696/artifacts/16999946873). coverage.py reporta **95 % combinado de sentencias y ramas** para el alcance configurado apps y config: 4.913 sentencias, 172 no cubiertas, 622 ramas y 94 parciales. Es una medición conjunta de esos paquetes, no cobertura exclusiva de código nuevo ni de archivos de prueba. En SonarCloud la métrica “Coverage on New Code” permanece en **0,0 %** porque el proyecto sigue en análisis automático y no importa este XML; no se presenta como cobertura efectiva del código nuevo.

## Navegadores y datos reproducibles

- [Regresión visual I1, run 49799772750](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49799772750), artefacto original [17000421330](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49799772750/artifacts/17000421330): acceso, catálogo y denegación para Bartender, Responsable y Administración, teclado/foco y cierre de sesión. CSS servido y comprobado.
- [Recorrido integrado I3, run 49799772783](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49799772783), artefacto auténtico [evidencias-t28-18, ID 17000171375](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49799772783/artifacts/17000171375), disponible hasta el 16/03/2027. El artefacto conserva 13 capturas originales: solicitud/historial/alerta; movimientos, stock bajo e indicador en escritorio y móvil; vistas comparables anteriores y posteriores a T27. La comparación anterior usa el commit pre-T27 d28d15534498572021d02c0a6151418440cbe2af.
- El JSON del recorrido verificó 11 preparaciones sintéticas; saldo 1.930 ml tras el primer consumo y 1.230 ml al final; solicitud aprobada de 700 ml; alerta adicional de 700 ml revisada; 12 movimientos, 12 filas de movimientos filtrados, una fila de stock bajo, indicador 1, dos eventos de solicitud y tres denegaciones server-side a Bartender.
- La [regresión visual I1/T18–T20 y evidencias Playwright integradas, run 49799772696](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49799772696) terminó satisfactoriamente y publicó [capturas T18, artefacto 17000211518](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49799772696/artifacts/17000211518), [T19, artefacto 17000301401](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49799772696/artifacts/17000301401) y [T20, artefacto 16999297451](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49799772696/artifacts/16999297451). Conserva además las evidencias previas de Fase E [16997629491](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49794527710/artifacts/16997629491) y el artefacto original de Fase D [16962694840](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49718751868/artifacts/16962694840).

Los seeds de demostración se ejecutan sobre bases sintéticas desechables: la regresión visual valida seed_i1_demo y seed_i1_catalog; el escenario integrado de T28 crea sus propios perfiles, organización y registros ficticios mediante el flujo del navegador. Los comandos idempotentes anteriores de I1/I2 quedan documentados en README; no se afirma que el run final haya importado datos de producción.

## Calidad estática e incidencias Sonar

El check [SonarCloud 153428939116](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/153428939116) terminó con **Quality Gate aprobado, 0 incidencias nuevas, 0 aceptadas y 0 Security Hotspots**. La cobertura de código nuevo reportada por Sonar es 0,0 % por la limitación del modo automático; el informe XML sí se genera como artefacto. Para importarlo habría que cambiar el proyecto a análisis CI, desactivar el análisis automático y configurar credenciales de scanner con acceso administrativo; no se pudo hacer ese cambio en esta intervención.

Hallazgos históricos identificados y tratados en la rama: T18 python:S3752 señaló organization_list y organization_detail sin métodos HTTP restringidos; ambas vistas de lectura se limitaron a GET y HEAD, conservando permisos y las vistas de escritura. Esta incidencia de seguridad es distinta del hallazgo de accesibilidad descrito arriba. T24, S3776 (AaJvyL7IbOyaJPKosJI3), señaló complejidad cognitiva de movement_report; se separaron helpers manteniendo filtros y comportamiento probado. También se simplificaron incidencias de mantenibilidad identificadas por anotaciones T18 en vistas y script de evidencias. El análisis actual no tiene hallazgos nuevos, pero no se afirma cierre global por clave ni que las nueve observaciones históricas tengan todas el estado cerrado en el proyecto.

## Índice de evidencia y estado

El detalle por cada PT-I3, los checks, los enlaces y los límites queda en [RESULTADOS_I3.md](RESULTADOS_I3.md). La matriz inicial, los estados antiguos, los registros T18–T27 y las fases anteriores de T28 se conservan; este apartado prevalece para la validación final de 16/12/2026.

T28/PR #48 permanece abierta para revisión independiente. No se integra la PR #48, no se cierra la issue #35 ni se declara cerrado I3. Las 38 h estimadas y las fechas originales se conservan; las horas efectivas acumuladas no se midieron. No se afirma que los 48 elementos del Product Backlog estén completados.


## Revalidación final sobre la corrección documental · 16/12/2026

Se corrigió la atribución de la anotación histórica para separar accesibilidad de python:S3752 (métodos HTTP). El commit [4d7a8599bff48338324fb68adca4bf6001552a49](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/4d7a8599bff48338324fb68adca4bf6001552a49) contiene documentación; el código funcional permanece en 9eea642.

Los workflows volvieron a ejecutar la validación del árbol corregido:
- [CI integrada 49802266317](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266317): **194/194 en 47,146 s**, PostgreSQL 17.12 desde base vacía, migraciones/checks correctos y sin migraciones pendientes. Repite el reporte coverage.py: **95 % combinado de sentencias y ramas** (4.913 sentencias, 172 no cubiertas, 622 ramas, 94 parciales), XML artifact [17003405041](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266317/artifacts/17003405041).
- [Playwright visual I1 49802266123](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266123) satisfactorio, capturas [16999349994](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266123/artifacts/16999349994).
- [Playwright integrado I3 49802266328](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266328) satisfactorio, 13 capturas auténticas [17001886469](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266328/artifacts/17001886469). Se repitió el escenario de 11 preparaciones con 12 movimientos, saldo 1.230 ml, solicitud/alerta de 700 ml, una fila de stock bajo, indicador 1 y tres denegaciones server-side a Bartender.
- [SonarCloud 153437505314](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/153437505314): Quality Gate aprobado, 0 incidencias nuevas, 0 aceptadas y 0 Security Hotspots. Sonar sigue mostrando 0,0 % de cobertura de código nuevo por análisis automático sin importación del XML.

Estos son los resultados más recientes y prevalecen para la validación de Fase F. La edición de los informes finales posterior a la revalidación es exclusivamente documental.


# Fase G — Aceptación independiente de T28 · 16/12/2026

La revisión independiente final del commit 1fa90d96805b5d99d230c097f2e14fa15127f5ef es favorable y autoriza integrar la PR #48. Se confirmaron 194/194 pruebas PostgreSQL 17.12 en 47,146 s, cobertura conjunta de sentencias y ramas del 95 %, 14/14 casos dentro del alcance, Django check y migraciones limpias, Playwright satisfactorio y SonarCloud aprobado con cero incidencias nuevas y cero Security Hotspots nuevos.

La corrección documental de este hito conserva la separación entre python:S3752 (métodos HTTP en vistas T18) y el aviso de accesibilidad de organization_form.html. La revisión de accesibilidad y su límite de identificación de regla se detallan arriba.

En este punto la integración está autorizada pero aún no registrada. Las comprobaciones posintegración, el cierre de issue #35 y el cierre técnico de I3 quedan pendientes hasta que main confirme la integración y sus validaciones. No se modifica la estimación de 5 h, las cinco historias, once tareas, 38 h totales ni la línea base 10–23/12/2026. Horas efectivas no medidas; no se completan por inferencia los 48 PB.


# Fase G — Posintegración y cierre técnico de I3 · 16/12/2026

La revisión independiente final fue favorable sobre el commit 1fa90d96805b5d99d230c097f2e14fa15127f5ef. La PR #48 se integró en main mediante [a4af83f996647abc409f949cc3a8669b4669d862](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/a4af83f996647abc409f949cc3a8669b4669d862); la issue #35 se cerró después de los checks.

**Validación posintegración:**
- [CI 49816344580](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49816344580): 194/194 en 43,060 s sobre PostgreSQL 17.12; base nueva, migraciones y Django check correctos, sin migraciones pendientes.
- [Playwright I1 49816344385](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49816344385), artefacto [17008277202](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49816344385/artifacts/17008277202): satisfactorio.
- [Playwright I3 49816344381](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49816344381), artefacto auténtico [17007702869](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49816344381/artifacts/17007702869): satisfactorio.
- [SonarCloud 153486895323](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/153486895323): Quality Gate aprobado, 0 Security Hotspots; el análisis posintegración de main muestra 19 incidencias nuevas por su período base, frente a cero nuevas en el análisis de PR. No se pudo obtener el detalle de esas 19 incidencias mediante las herramientas disponibles; no se atribuyen a T28 sin esa evidencia. La lista queda para investigación de calidad. La métrica Sonar de cobertura nueva sigue en 0,0 % por no importar coverage.xml en análisis automático.

T28 queda técnicamente aceptada y cerrada el 16/12/2026. El cambio T28 → Done en GitHub Projects queda pendiente: no hay acceso al tablero en esta sesión. I3 conserva 5 historias, 11 tareas, 38 h estimadas y línea base 10–23/12/2026. Las horas efectivas no se midieron. No se declaran completos los 48 elementos del Product Backlog.
