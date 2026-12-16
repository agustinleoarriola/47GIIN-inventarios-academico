# Índice de evidencias para el Informe #3

**Estado:** recopilación parcial a 16/12/2026. Este índice no es el Informe #3.  
**Fuentes:** GitHub Actions y artefacto original del recorrido T28. Las capturas son originales del workflow y no se han retocado.

## E01–E06 · capturas de navegador pendientes

La sesión no dispone de navegador de ChatGPT Work. El gestor de entornos respondió: “Manage environments from an active thread of your Dot.” No se pudo abrir una sesión Work autenticada, capturar el tablero ni cambiar estados. Por tanto, las capturas E01–E06 no se incluyen ni se fabrican.

| ID | Captura solicitada | Fuente para obtenerla al disponer del navegador | Estado |
|---|---|---|---|
| E01 | Sprint Backlog I3 completo: 5 historias, 11 tareas, 16 elementos y 38 h | [GitHub Projects · Sprint 3](https://github.com/users/agustinleoarriola/projects/1/views/5) | No capturada; validar y regularizar T28 → Done en Projects. |
| E02 | Issue representativa con trazabilidad | [Issue #35](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/35) (cerrada) | No capturada. |
| E03 | Estructura actual del repositorio | [Repositorio](https://github.com/agustinleoarriola/47GIIN-inventarios-academico) | No capturada. |
| E04 | Historial de commits | [Commits de main](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commits/main/) | No capturada. |
| E05 | GitHub Actions con 194 pruebas satisfactorias | [CI posintegración 49816344580](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49816344580) | Resultado verificado; captura no obtenida. |
| E06 | SonarCloud y Quality Gate | [Check posintegración 153486895323](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/153486895323) | Resultado verificado; captura no obtenida. |

## Evidencias funcionales originales

El ZIP consolidado ya conservado en Actions es el artefacto original [evidencias-t28-21, ID 17007702869](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49816344381/artifacts/17007702869). Contiene 13 PNG auténticos generados en el run [49816344381](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49816344381), sin retoque:

| Captura del ZIP | Contenido |
|---|---|
| despues-t27/01-solicitud-historial-alerta-escritorio.png | Solicitud, historial y alerta en escritorio. |
| despues-t27/02-informe-movimientos-escritorio.png | Informe de movimientos filtrado en escritorio. |
| despues-t27/02-informe-movimientos-movil.png | Informe de movimientos filtrado en móvil. |
| despues-t27/03-stock-bajo-escritorio.png | Informe de stock bajo en escritorio. |
| despues-t27/03-stock-bajo-movil.png | Informe de stock bajo en móvil. |
| despues-t27/04-indicador-escritorio.png | Indicador en escritorio. |
| despues-t27/04-indicador-movil.png | Indicador en móvil. |
| antes-t27/02-informe-movimientos-escritorio.png | Informe de movimientos pre-T27 en escritorio. |
| antes-t27/02-informe-movimientos-movil.png | Informe de movimientos pre-T27 en móvil. |
| antes-t27/03-stock-bajo-escritorio.png | Stock bajo pre-T27 en escritorio. |
| antes-t27/03-stock-bajo-movil.png | Stock bajo pre-T27 en móvil. |
| antes-t27/04-indicador-escritorio.png | Indicador pre-T27 en escritorio. |
| antes-t27/04-indicador-movil.png | Indicador pre-T27 en móvil. |

El run registró 11 preparaciones sintéticas, 12 movimientos, una fila de stock bajo y valor de indicador 1. La versión pre-T27 se ejecutó desde el commit d28d15534498572021d02c0a6151418440cbe2af. El artefacto expira el 16/03/2027; descargarlo desde GitHub Actions antes de esa fecha para conservar una copia local.

## Verificaciones textuales asociadas

- [194/194 pruebas y checks](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49816344580)
- [Quality Gate](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/153486895323): aprobado, con 0 Security Hotspots; el análisis de main cuenta 19 incidencias nuevas según su período base, pendientes de identificación.
- [Merge de T28 en main](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/commit/a4af83f996647abc409f949cc3a8669b4669d862)
