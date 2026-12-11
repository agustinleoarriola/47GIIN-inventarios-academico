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

## Refuerzo tras la revisión independiente del 11/12/2026

Agustín confirmó la ejecución #53 y revisó `4003e7472161d80710e46b952851a309b09259ca`. Solicitó reforzar la estabilidad organizativa y la clasificación de las configuraciones antes de aceptar la integración.

| Operación | Protección comprobable |
|---|---|
| Guardado por instancia | La organización de un proveedor o materia persistidos es estable. También se conserva la unidad base de la materia y la materia propietaria de una presentación existente. En actualizaciones parciales se consultan y bloquean las filas persistidas para validar los campos que quedarán almacenados. |
| Asociación del proveedor | La FK admite nulo. Una asignación nueva requiere proveedor activo de la organización de la materia. La baja posterior mantiene consultable la asociación previa. |
| Escritura masiva | Los gestores público y base de los tres modelos rechazan `update` y `bulk_update` sobre relaciones o magnitudes protegidas y rechazan `bulk_create`, incluido el modo de actualización por conflicto. Para escribir esos campos se usa el guardado validado por instancia. Se permiten actualizaciones masivas ordinarias de campos como el nombre o la actividad. El gestor base aplica también las restricciones a las reasignaciones masivas desde relaciones inversas. |
| Estado | Los tres valores nulos dan «Sin configurar». Solo una materia activa con umbrales completos y representables, mínimo no negativo, objetivo superior y presentación propia activa con equivalencia válida da «Configurada». Una configuración parcial, inválida o afectada por una baja da «Suspendida». El estado se evalúa sobre los valores de la instancia consultada. Un consumidor que retenga una instancia tras otra escritura debe recargarla. |

**Límite de integridad.** Las claves foráneas, la unicidad y el CHECK de umbrales se aplican en PostgreSQL. Las reglas entre tablas, de actividad y de conversión se aplican en el ORM de los modelos en ejecución. SQL directo, gestores construidos expresamente sin estas validaciones y modelos históricos de migración requieren controles propios. Las pruebas de legado preparan así datos inconsistentes para seguir verificando su lectura y el aislamiento. La migración de este refuerzo registra los gestores base en el estado de Django y conserva los datos y las columnas.

**Resultado del refuerzo.** El [run #56](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48783545069) verificó el commit `5021c500712682a6e315692e21203f222e239661` sobre PostgreSQL 17.12. Pasaron **144/144 pruebas en 10,712 segundos**, incluidas las 140 anteriores y cuatro nuevas. Se ejecutaron migraciones, chequeo de Django y detección de migraciones pendientes. La regresión incluye permisos por rol, aislamiento, saldos, movimientos, preparaciones, referencias históricas y asignación opcional del proveedor.

Los recorridos Playwright T18, T19 y T20 finalizaron correctamente. El [artefacto evidencias-t20-56](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48783545069/artifacts/16522119143) conserva cuatro capturas y el JSON del commit probado. SHA-256 del archivo: `c562c765280fa4b3400de489f376303fe8f416347e488b7dcfe82c042c5dba36`. La [validación visual I1](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48783544997) también pasó.

[SonarCloud del commit probado](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/149978156849): Quality Gate aprobado, cero incidencias nuevas y cero Security Hotspots. SonarCloud indica 0,0 % de cobertura de código nuevo. La PR sigue pendiente de aceptación independiente final.

## Aceptación técnica independiente · 11/12/2026

Agustín Arriola revisó `c2ec94851acacc185fa6d9d966102e56e8b1cf78` y aceptó técnicamente T20. Confirmó 144/144 pruebas en PostgreSQL 17.12 (134 de regresión y diez de T20) en 10,712 segundos, Playwright T18–T20 satisfactorio y Quality Gate aprobado con cero incidencias nuevas y cero Security Hotspots. El único cambio posterior al commit probado `5021c500712682a6e315692e21203f222e239661` fue este informe. Quedaron resueltas las observaciones sobre estabilidad organizativa, operaciones masivas, relaciones inversas y estado de reposición.

HU-I3-01 completa sus criterios mediante organizaciones (T18), proveedores (T19) y asociación opcional proveedor–presentación con conservación histórica (T20). HU-I3-02 continúa en curso por T21 y T22. La aceptación se limita a los criterios verificados del incremento. Se mantienen los límites del ORM y las mejoras previstas para T27/T28.
