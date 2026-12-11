# Resultados de T20 · Configurar umbrales y presentaciones de reposición

Issue #27 · PB-025 · HU-I3-02 · Estimación original de 4 h. Pendiente de revisión independiente en [PR #40](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/pull/40).

## Versión y entorno

Base de main tras T19: `4a8126735168c6b6928906a9658ec8e4d3280d82`. Implementación inicial: `500ca1d66b1348202e0b67da8d8b0d811b6b4d44`. Ajuste de regresión histórica: `39b8364d5389df56cf72270404e94113cb1f592f`. Versión probada con el selector accesible corregido: `ce003d75b5a57bec1cc74bb00184f327020413bf`. Ubuntu 24.04, Python 3.12.14, Django 5.2.19, PostgreSQL 17.12 y Chromium con Playwright 1.63.0 en GitHub Actions.

## Comprobaciones

El [primer intento](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48781349218) detectó comprobaciones diferidas de claves foráneas al migrar el esquema histórico en la prueba de compatibilidad de T18. La prueba ahora resuelve esas comprobaciones antes del cambio de esquema. El caso histórico también verifica que 0,5 L siguen convirtiéndose en 500 ml y que las presentaciones previas conservan proveedor nulo.

La [ejecución integrada](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48782044983) ejecutó `manage.py migrate --noinput`, `manage.py check`, `manage.py makemigrations --check --dry-run` y `manage.py test --verbosity 2`. Se verificó también la [regresión visual de I1](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48781593688).

## Criterios y alcance

| Caso | Resultado dentro de T20 |
|---|---|
| PT-I3-01 | El proveedor es opcional. Se admite una asignación nueva a un proveedor activo de la misma organización. Se rechazan proveedores inactivos o ajenos y se conserva la referencia consultable al desactivar un proveedor. Junto al CRUD aceptado en T18/T19, quedan cubiertos técnicamente los criterios pendientes de HU-I3-01. La historia sigue en curso hasta la aceptación independiente. |
| PT-I3-02 | Se conservan datos y conversiones anteriores. La migración admite materias primas sin configuración y presentaciones sin proveedor. Cobertura de compatibilidad para este incremento. |
| PT-I3-04 | Configuración íntegra o vacía, mínimo cero admisible, objetivo estrictamente superior, límites de precisión y presentación propia activa con conversión admisible. La baja de la materia o presentación suspende la configuración y mantiene sus referencias. Se verifican saldo, movimientos y preparaciones antes y después. |
| PT-I3-12 | Cobertura parcial de I3. Las rutas de reposición comprueban en servidor organización, membresía, perfil y pertenencia, incluso en POST directos. Responsable gestiona, Administración consulta y Bartender recibe acceso denegado. |
| PT-I3-13 | Cobertura parcial de I3. Se conserva la asociación histórica al proveedor y la configuración suspendida. Los casos integrales que requieren solicitudes corresponden a tareas posteriores. |

## Evidencias del 11/12/2026

La ejecución #53 superó **140/140 pruebas en 14,391 segundos** (134 de regresión y seis nuevas de T20). Django completó la migración, el chequeo del sistema y la comprobación de modelos sin cambios pendientes. En el [intento #52](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48781593645), la suite había pasado en 11,717 segundos, pero Chromium se detuvo al buscar la etiqueta de proveedor mediante coincidencia exacta. La versión probada corrige el selector del recorrido.

El comando `.venv/bin/python .github/scripts/t20_browser_evidence.py` recorrió desde la organización el rechazo de un objetivo igual al mínimo, el guardado con mínimo cero y la asignación del proveedor. También verificó la consulta por Administración y el HTTP 403 para Bartender. Los recorridos T18 y T19 finalizaron satisfactoriamente en la misma ejecución.

[Artefacto original evidencias-t20-53](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48782044983/artifacts/16521527122), disponible en Actions hasta el 11/03/2027. Contiene cuatro capturas PNG y `resultados.json` con el commit. SHA-256 del ZIP: `a69618ecbaae46dab967eaeed13a34288ce2aa696b7eb2ffa209c314db305edb`.

[SonarCloud, análisis del commit probado](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/149973048154): Quality Gate aprobado, cero incidencias nuevas, cero Security Hotspots y 0,0 % de duplicación en código nuevo. La cobertura publicada por Sonar es 0,0 % en código nuevo. Las mejoras históricas de accesibilidad y de mantenibilidad/configuración de cobertura siguen previstas para T27/T28.
