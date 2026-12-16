# RESULTADOS_I3.md — Balance técnico y verificación final

**Iteración:** I3 · línea base original: 10–23/12/2026 · **estimación conservada:** 38 h · **horas efectivas:** no medidas, por lo que no se calcula una desviación cuantitativa.  
**Estado de entrega:** T28 aceptada independientemente y PR #48 integrada. Cierre técnico de I3 registrado el 16/12/2026 tras validación posintegración. La regularización de estado de T28 en GitHub Projects está pendiente por falta de acceso al tablero. El Product Backlog conserva sus 48 elementos; no se afirma que todos estén completados.

## Commits y entorno validado

- Base main usada por T28: f9e4a694292411983e551c76eb32592cce3878d8.
- Commit funcional candidato: [9eea642d6e2fca9b89dde47efaf7ec9e62248360](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/9eea642d6e2fca9b89dde47efaf7ec9e62248360).
- Commit de documentación y corrección de atribución Sonar, sobre el que se repitieron los checks: [4d7a8599bff48338324fb68adca4bf6001552a49](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/4d7a8599bff48338324fb68adca4bf6001552a49); no introduce cambios funcionales respecto al código candidato.
- Entorno Actions: Ubuntu 24.04, Python 3.12.14, Django 5.2.19, PostgreSQL 17.12, base vacía creada para la ejecución. Migraciones aplicadas, manage.py check sin incidencias y makemigrations --check --dry-run sin cambios.
- [CI integrada 49802266317](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266317): **194/194 en 47,146 s**, instrumentadas con coverage.py.
- [Playwright visual I1 49802266123](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266123) y [escenario integrado T28 49802266328](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266328) satisfactorios.
- [SonarCloud 153437505314](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/153437505314): Quality Gate aprobado, 0 incidencias nuevas y 0 Security Hotspots.

### Revisión independiente y atribución Sonar

La revisión independiente final fue favorable sobre el commit 1fa90d96805b5d99d230c097f2e14fa15127f5ef y autorizó integrar PR #48. Se registra esta aceptación técnica; queda pendiente confirmar la integración y sus checks posintegración antes de cerrar issue #35/T28/I3.

T18 python:S3752 se refería a métodos HTTP no restringidos en organization_list y organization_detail; se limitó esas vistas a GET y HEAD. Es un hallazgo de seguridad distinto del aviso de accesibilidad en organization_form.html. La anotación de accesibilidad AaJcohru7mhT4IzxbDfF no tiene una regla Sonar identificable en la evidencia disponible; la semántica se corrigió y se verificó en navegador sin afirmar el cierre global por clave. T24 S3776 corresponde a complejidad de movement_report y fue tratada con helpers.

La cobertura coverage.py es **95 % conjunta de sentencias y ramas** en apps y config (4.913 sentencias, 172 no cubiertas, 622 ramas, 94 parciales). Sonar “Coverage on New Code” informa 0,0 % porque el análisis automático no importa el XML; no se interpreta como una medida equivalente. El artefacto XML es [coverage-python, ID 17003405041](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266317/artifacts/17003405041).

## Resultado por los 14 casos PT-I3

Cada resultado se limita al alcance implementado y probado. La última columna indica evidencia verificable; el commit común de pruebas es 6ca5b2f3 (árbol probado), y el código funcional corresponde a 9eea642. La revisión independiente final de T28 sigue pendiente.

| Caso | Pruebas ejecutadas en la suite final | Resultado acreditado | Evidencia |
|---|---|---|---|
| **PT-I3-01 Organización y proveedor** | apps/access/test_organizations.py, apps/catalog/test_suppliers.py, apps/catalog/test_replenishment.py | CRUD, baja lógica, unicidad/organización, perfiles y conservación de referencias cubiertos por módulos aceptados; sin recorrido de datos reales. | [CI 49802266317](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266317); [T18](RESULTADOS_T18.md), [T19](RESULTADOS_T19.md), [T20](RESULTADOS_T20.md) |
| **PT-I3-02 Compatibilidad I1/I2** | apps/access/test_t18_migration_compatibility.py, apps/catalog/test_supplier_migration.py, migración limpia de CI | Migración desde base nueva y pruebas de preservación de datos sintéticos/versiones previas satisfactorias. No se cargó un dump de producción. | [CI 49802266317](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266317) |
| **PT-I3-03 Umbrales y necesidad** | apps/catalog/test_replenishment.py, apps/replenishment/test_automatic.py, apps/inventory/test_low_stock.py | Superior/igual/inferior, configuración excluida y necesidad estricta cubiertos; T22 genera tras consumo confirmado. | [CI 49802266317](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266317) |
| **PT-I3-04 Configuración** | apps/catalog/test_replenishment.py | Mínimo/objetivo, presentación compatible y estado válido probados; invalidaciones no producen persistencia parcial. | [CI 49802266317](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266317) |
| **PT-I3-05 Cantidad por envases** | apps/replenishment/test_automatic.py, pruebas de unidades | Redondeo superior exacto/no exacto con Decimal y compatibilidad dimensional; no se usa float. | [CI 49802266317](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266317) |
| **PT-I3-06 Consumo confirmado** | apps/preparations/tests.py, apps/replenishment/test_automatic.py | Atomicidad, rollback, replay/idempotencia y ausencia de efectos en consumo rechazado cubiertos. | [CI 49802266317](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266317) |
| **PT-I3-07 Concurrencia y unicidad** | PreparationConcurrencyTests, pruebas concurrentes de reposición | Conexiones PostgreSQL independientes verifican unicidad, concurrencia de consumos y rollback; una Pendiente como máximo. | [CI 49802266317](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266317); [Fase C T28](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49714409409) |
| **PT-I3-08 Historial de solicitud** | apps/replenishment/test_automatic.py, apps/replenishment/tests.py | Eventos de creación/cambio/revisión con cantidades, actor, fecha y consumo; historial terminal/inmutable probado. | [CI 49802266317](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266317) |
| **PT-I3-09 Estados, revisión y alertas** | apps/replenishment/test_reviews.py, apps/replenishment/test_automatic.py | Transiciones, autorización, alerta posterior a aprobación y revisión sin duplicar cantidades aprobadas cubiertas. | [CI 49802266317](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266317); [recorrido integrado](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266328) |
| **PT-I3-10 Informe de movimientos** | apps/inventory/test_report.py, recorrido Playwright T28 | Filtros, fechas inclusivas, unidades, signos, orden, permisos e inmutabilidad; captura filtrada en escritorio/móvil. | [Playwright 49802266328](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266328), [artefacto 17001886469](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266328/artifacts/17001886469) |
| **PT-I3-11 Stock bajo e indicador** | apps/inventory/test_low_stock.py | Consistencia Repeatable Read, prioridad de solicitudes, una fila, coincidencia informe/indicador y consulta sin escrituras. Playwright muestra una fila y contador 1. | [Playwright 49802266328](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266328), [artefacto 17001886469](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266328/artifacts/17001886469) |
| **PT-I3-12 Permisos y aislamiento** | Pruebas de vistas Access/Catalog/Preparations/Replenishment/Inventory; Playwright perfiles | Menús por perfil y denegación server-side directa comprobados; recorrido de los tres perfiles y 3 denegaciones a Bartender. | [I1 visual 49802266123](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266123), [T28 49802266328](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266328) |
| **PT-I3-13 Integridad y lectura sin efectos** | Pruebas de inmutabilidad de Access/Catalog/Preparation/Replenishment/Inventory; test_low_stock.py | Lecturas no cambian movimientos, saldo, solicitud, eventos ni alertas; referencias históricas conservadas. | [CI 49802266317](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266317), [Fase C T28](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49714409409) |
| **PT-I3-14 Regresión y entrega** | Suite completa, migraciones/checks, Playwright I1/I2/I3, coverage y Sonar | 194/194; checks limpios; tres workflows de navegador satisfactorios; análisis Sonar aprobado. Resultado integrado final; aceptación independiente aún pendiente. | [CI 49802266317](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266317), [I1 49802266123](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266123), [T28 49802266328](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266328), [Sonar 153437505314](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/153437505314) |

Las filas PT-I3-10 y PT-I3-11 ahora cuentan con evidencia específica de navegador, añadida en T28. El artefacto integrado incluye capturas auténticas antes/después de T27; no se retocaron.

## Índice de commits, ejecuciones y artefactos

| Elemento | Referencia |
|---|---|
| Código funcional T28 candidato | [9eea642](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/9eea642d6e2fca9b89dde47efaf7ec9e62248360) |
| Árbol final probado (documentación/workflows, código sin cambios) | [6ca5b2f](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/4d7a8599bff48338324fb68adca4bf6001552a49) |
| CI integrada PostgreSQL/cobertura | [49802266317](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266317) · coverage artifact [17003405041](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266317/artifacts/17003405041) |
| Browser I1 y perfiles | [49802266123](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266123) · artifact [16999349994](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266123/artifacts/16999349994) |
| Browser integrado y capturas T28 | [49802266328](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266328) · artifact [17001886469](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49802266328/artifacts/17001886469) |
| SonarCloud | [153437505314](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/153437505314) |
| Evidencia integrada previa de Fase E con CSS verificado | [artifact 16997629491](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49794527710/artifacts/16997629491) |
| Evidencia original de Fase D | [artifact 16962694840](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49718751868/artifacts/16962694840) |

## Definition of Done — evaluación individual

| Criterio documentado en Sprint 3 | Evaluación Fase F |
|---|---|
| Criterios obligatorios de tarea verificados y resultados documentados | Evidencia técnica y aceptación independiente final de T28 registradas; PR #48 integrada e issue #35 cerrada. La regularización de Projects queda pendiente. |
| Compatibilidad, migraciones y datos I1/I2 | Base nueva migrada; pruebas de compatibilidad y preservación de datos sintéticos pasan. Sin restauración de un dump real, que está fuera del alcance académico. |
| Autorización server-side y aislamiento organizativo | Suite y recorridos de perfiles pasan; acceso directo denegado según matriz. |
| Decimal, unidades, límites y redondeo | Suite de configuración/reposición/consumos pasa; NUMERIC y Decimal conservados. |
| Atomicidad, idempotencia y concurrencia PostgreSQL | Suite completa incluye pruebas concurrentes reales y rollback; fases T21/T22 mantienen evidencia específica. |
| Estados, historial inmutable, aprobación y alertas | Pruebas de transición/eventos y recorrido integrado pasan; alerta revisada conservada sin duplicar autorizaciones. |
| Informes e indicador de solo lectura coherentes | T24–T26, prueba concurrente de T25 y Playwright T28 satisfacen filtros, consistencia y no mutación. |
| Suite/checks sobre PostgreSQL 17.12 | 194/194, Django check y sin migraciones pendientes en run final. |
| Modelo ER, roles, trazabilidad, README y evidencias | Actualizados/preservados en PR #48; commits y artefactos indexados. |
| Datos exclusivamente ficticios | Los tests y el recorrido usan datos sintéticos; no se incorporaron datos de un negocio. |
| Horas reales observadas | No evaluable: no existe registro medido de esfuerzo efectivo. Se conservan las 38 h estimadas sin inventar horas ni desviación numérica. |
| Aceptación independiente y estado de cierre | Aceptación favorable, PR #48 integrada e issue #35 cerrada; T28 → Done en Projects pendiente de acceso al tablero. |

La Definition of Done queda satisfecha en los criterios técnicos y de aceptación. Las horas efectivas no fueron medidas y por ello no se calcula desviación; la actualización T28 → Done en GitHub Projects queda pendiente de regularización administrativa. El cierre técnico de I3 está registrado, sin declarar completos los 48 elementos del Product Backlog.

## Balance técnico, desviaciones y retrospectiva

- **Alcance:** se completa el sistema académico I3 a través de T18–T28 dentro de sus historias aprobadas. Se conservan limitaciones funcionales documentadas (por ejemplo, los módulos I1/I2 que aún dependen de la organización demo); no se adelantan compras, recepción, precios ni facturación.
- **Desviación de calendario/esfuerzo:** no puede cuantificarse el esfuerzo real porque no se midieron horas. No se modifica la línea base 10–23/12/2026, las estimaciones originales ni las 38 h; no se infiere que la planificación se cumpliera por duración de las Actions.
- **Lecciones:** las verificaciones deben ejecutarse en una base PostgreSQL real desde estado limpio; fixtures y limpieza transaccional necesitan reflejar triggers históricos; la evidencia de navegador debe confirmar la carga efectiva de CSS; una fotografía de cobertura de Sonar no equivale al reporte coverage.py; conservar matrices históricas y añadir reconciliaciones fechadas evita perder trazabilidad.
- **Pendientes residuales:** regularizar/verificar T28 → Done en GitHub Projects; revisar las 19 incidencias que Sonar cuenta como nuevas en main, porque el detalle no fue accesible y no se atribuyen a T28; configuración administrativa de SonarCloud para importar coverage.xml. No se simula ninguno como hecho.


## Fase G — Aceptación, integración y cierre técnico · 16/12/2026

La revisión independiente final aceptó T28 sobre 1fa90d96805b5d99d230c097f2e14fa15127f5ef. La [PR #48](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/pull/48) se integró en main mediante merge commit [a4af83f996647abc409f949cc3a8669b4669d862](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/a4af83f996647abc409f949cc3a8669b4669d862). Los únicos cambios posteriores a la aceptación en la rama fueron los dos ajustes documentales solicitados: corrección de la fila PT-I3-11 y distinción de S3752 frente a accesibilidad.

La issue [#35](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/35) se cerró como completada el 16/12/2026 a las 14:14:44 UTC, tras los checks posintegración:

- [CI integrada 49816344580](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49816344580): 194/194 en **43,060 s**, PostgreSQL 17.12 desde base vacía, migraciones, Django check y makemigrations --check --dry-run satisfactorios.
- [Playwright visual I1 49816344385](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49816344385) satisfactorio; [artefacto 17008277202](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49816344385/artifacts/17008277202).
- [Playwright integrado I3 49816344381](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49816344381) satisfactorio; [capturas 17007702869](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49816344381/artifacts/17007702869).
- [SonarCloud posintegración 153486895323](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/153486895323): Quality Gate aprobado y 0 Security Hotspots. El análisis de PR #48 había informado 0 incidencias nuevas; el análisis posintegración de main informa **19 incidencias nuevas** según su período base. La lista detallada no se pudo consultar en esta sesión, por lo que no se atribuyen a T28 ni se declara que sean de severidad concreta. Quedan como seguimiento de calidad; la cobertura de código nuevo Sonar continúa en 0,0 % por la limitación de importación del XML en análisis automático.

## Cierre técnico de I3

I3 queda técnicamente cerrada con T18–T28 verificados/aceptados en sus alcances y sus resultados preservados. La iteración mantiene las cinco historias, once tareas, 38 h estimadas y la línea base 10–23/12/2026; no se registran horas efectivas no medidas ni desviación numérica. El Product Backlog sigue conteniendo 48 elementos y no se marca completo por este cierre.

T28 debe figurar Done en GitHub Projects; ese cambio y la verificación de su estado no se realizaron porque la sesión no dispone de herramientas de acceso a Projects. Issue #35 sí está cerrada. La fecha efectiva documentada de cierre técnico es **16/12/2026**.
