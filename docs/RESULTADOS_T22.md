# Resultados de T22 · Generación de solicitudes tras consumo confirmado

[Issue #29](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/29) · PB-033 · HU-I3-02 · Estimación original de 5 h. [PR #42](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/pull/42) pendiente de revisión independiente.

## Versión y verificación

Rama feature/t22-automatic-replenishment creada desde main en `be203ab7dc04d19d8a8238d5203e0b6658454404`. Commit funcional `f41d316563b80445abf6704e63dcc3b951c6e4bc`, validado el 12/12/2026. Evidencias recopiladas el 13/12/2026. Ubuntu 24.04, Python 3.12.14, Django 5.2.19, PostgreSQL 17.12 y Chromium con Playwright 1.63.0.

En la [ejecución integrada #62](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48968785154) se ejecutaron `manage.py migrate --noinput`, `manage.py check`, `manage.py makemigrations --check --dry-run` y `manage.py test --verbosity 2`. Se aplicó la migración de alertas, pasó el chequeo del sistema y los modelos quedaron sin migraciones pendientes. Resultado: **167/167 pruebas en 22,277 segundos** (155 de regresión y 12 específicas de T22).

- Se probaron las tres fronteras del mínimo, el múltiplo exacto y no exacto, la conversión de envases y el máximo NUMERIC. Una configuración suspendida y una materia sin configurar quedaron excluidas.
- Una preparación con dos materias configuradas produjo las cantidades correspondientes a cada saldo final. Un cambio posterior de presentación conservó el múltiplo de la instantánea de la solicitud Pendiente.
- Se comprobó creación y actualización con SYSTEM y referencia al consumo. Un replay o un recálculo de igual cantidad dejaron intacto el historial. Con una aprobación de 2000 ml, el primer consumo posterior quedó cubierto. El siguiente generó una alerta vinculada al consumo y a la aprobación, manteniéndose una sola solicitud.
- Un desbordamiento en la segunda materia forzó el rollback de la preparación, registro idempotente, consumos, movimientos nuevos y reposición. Se comprobó la ausencia de solicitudes, eventos y alertas al finalizar. También se probaron consumo rechazado y movimiento ajeno al flujo.
- Dos recetas distintas se registraron simultáneamente mediante conexiones PostgreSQL con PID diferentes. Ambas consumieron la misma materia. Se obtuvo una Pendiente final de 100 unidades base, con dos eventos sucesivos de 50 y 100.

Pasaron la [regresión visual I1](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48968785179) y los recorridos de [T18](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48968785154/artifacts/16614890777), [T19](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48968785154/artifacts/16614672110) y [T20](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48968785154/artifacts/16614711910). [SonarCloud](https://sonarcloud.io/dashboard?id=agustinleoarriola_47GIIN-inventarios-academico&pullRequest=42) aprobó el Quality Gate: cero incidencias nuevas, cero Security Hotspots y cobertura publicada de código nuevo de 0,0 %. Continúa el seguimiento en T28.

## Evaluación

Los criterios técnicos de HU-I3-02 definidos en SPRINT_3.md quedan cubiertos por la configuración aceptada en T20, la unicidad e historial de T21 y la generación transaccional verificada en T22. La aceptación independiente sigue pendiente. La interacción posterior del Responsable con solicitudes y alertas pertenece a HU-I3-03/T23. Véanse el [modelo](MODELO_DATOS_I3.md) y la [matriz de cobertura](TRAZABILIDAD_Y_CALIDAD_I3.md).

## Verificación definitiva de la rama · 13/12/2026

Commit funcional `f19cf4fa08b1f1f135e6f1313fb0d3c1212e5463`. En la [ejecución integrada #63](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49116865346) pasaron **169/169 pruebas en 20,593 segundos**, con 155 de regresión y 14 específicas de T22 en PostgreSQL 17.12. Pasaron la migración, Django check y la comprobación de migraciones pendientes. Se ejecutaron los mismos comandos y versiones del entorno descritos arriba.

Dos pruebas adicionales verifican (1) el recálculo de una Pendiente ya existente junto con la alerta por el déficit que excede una aprobación anterior y (2) la reversión de una alerta ya insertada cuando una segunda materia provoca desbordamiento en la misma transacción. En el primer caso, con déficit total de 1400 ml y 1000 ml aprobados, el residual de 400 ml se redondeó a 500 ml. Pendiente y alerta representan la misma necesidad; solo la Pendiente es una solicitud. En el segundo caso se compararon los recuentos de las siete entidades antes y después del fallo, incluidas las filas históricas preexistentes.

Pasaron la [regresión visual de I1](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49116865332) y los recorridos de [T18](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49116865346/artifacts/16677252209), [T19](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49116865346/artifacts/16677266967) y [T20](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/49116865346/artifacts/16677511135). El [informe de SonarCloud en la PR](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/pull/42#issuecomment-7673356887), actualizado después del commit funcional, registra Quality Gate aprobado, cero incidencias nuevas, cero Security Hotspots y cobertura publicada de código nuevo de 0,0 %.

El inicio de T22 está registrado en la [issue #29](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/29#issuecomment-7673376506). El estado del campo Status del tablero para T22 queda pendiente de verificación.

## Aceptación técnica independiente · 13/12/2026

La revisión independiente de la PR #42 fue favorable sobre `f18672d0a6bd014c70e8925d9427d5e2521e213b`. Se aceptaron las 169/169 pruebas, la generación automática, la concurrencia, la atomicidad, la idempotencia, las alertas internas y el Quality Gate. Los criterios técnicos de HU-I3-02 quedan aceptados. La revisión operativa de alertas corresponde a HU-I3-03 y continúa pendiente. La estimación original de T22 es de 5 h.
