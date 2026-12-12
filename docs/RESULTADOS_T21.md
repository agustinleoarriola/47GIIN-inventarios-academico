# T21 · Solicitudes internas, estados e historial

12/12/2026 · [Issue #28](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/issues/28) · PB-011 · [PR #41](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/pull/41). T21, HU-I3-02 y HU-I3-03 figuran en curso. La estimación de 3 h pertenece una sola vez a T21. Pendiente de revisión independiente.

## Versión y entorno

Rama feature/t21-replenishment-model, creada desde main en `a95977b905a8f500be023938809ee8cb089b05e0`. Primera implementación `83c53d7d445e6d26359b80f8591d5af9ac2274e2`. Commit funcional probado `4b5cf0d888f0eb0c70a12cd591ab2aa3c536b6c1`. El informe y la matriz se publican tras la validación.

GitHub Actions, Ubuntu 24.04, Python 3.12.14, Django 5.2.19, PostgreSQL 17.12 mediante Docker Compose y Chromium mediante Playwright 1.63.0. El [job integrado #59](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48966034749/job/150605941223) completó las siguientes comprobaciones:

| Comando | Resultado |
|---|---|
| `manage.py migrate --noinput` | Se aplicaron replenishment.0001_initial y 0002_request_audit. |
| `manage.py check` y `manage.py makemigrations --check --dry-run` | Chequeo satisfactorio, sin cambios de modelo pendientes. |
| `manage.py test --verbosity 2` | **152/152 en 10,479 s**. Incluye las 144 regresiones y ocho pruebas específicas. |

## Resultados de integridad

- Dos trabajadores se sincronizaron mediante una barrera y usaron conexiones PostgreSQL con PID distintos para crear una Pendiente del mismo material y organización. Se confirmó una creación y un rechazo por el índice parcial `one_pending_request_per_material`. Quedaron una solicitud y un evento.
- Se probaron la creación, el cambio de cantidad y ambas revisiones terminales. Se rechazaron reaperturas, cantidades inválidas y la reutilización del mismo consumo en otra versión de la solicitud. El fallo de inserción del evento revirtió la actualización de cantidad.
- Se verificaron la autoría separada del consumo y la gestión, los permisos de perfil y membresía, y el rechazo de referencias ajenas. Se ejercitaron la protección de borrado de la presentación y la inmutabilidad de eventos por ORM y SQL. PostgreSQL rechazó una actualización sin evento correspondiente.
- La prueba de migración reinstaló T21 sobre datos sintéticos persistidos y comparó filas completas antes y después en organización, proveedor, materia configurada, presentación, consumo y movimiento. La solicitud conserva la equivalencia original de 500 ml aunque cambie el envase en catálogo.

## Regresiones visuales y calidad

Pasaron los recorridos existentes en Chromium y se publicaron sus artefactos: [T18](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48966034749/artifacts/16613009344), [T19](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48966034749/artifacts/16613248929) y [T20](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48966034749/artifacts/16613690059). Pasó también la [regresión visual de I1](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48966034723). T21 se verifica mediante servicios y base de datos.

[SonarCloud](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/150606060908) aprobó el Quality Gate del commit funcional: cero incidencias nuevas, cero Security Hotspots y 0,0 % de duplicación en código nuevo. La cobertura publicada por SonarCloud es 0,0 %; su configuración sigue prevista para T28.

La [matriz de trazabilidad](TRAZABILIDAD_Y_CALIDAD_I3.md) detalla la cobertura parcial de PT-I3-07, PT-I3-08, PT-I3-09, PT-I3-12 y PT-I3-13. Quedan pendientes los escenarios integrales de generación tras consumo, actualización operativa, alertas y revisión en pantalla.

## Revisión acotada de integridad · 12/12/2026

Agustín revisó el commit documental ab786238 y confirmó los resultados del run #59. Se contrastaron dos versiones del esquema en una base de pruebas PostgreSQL 17.12. En 0002 se insertaron una solicitud y su evento de creación con un consumo válido y una presentación de otra materia de la misma organización. PostgreSQL aceptó el par al comprobar todas las restricciones diferidas. Se revirtió la transacción de prueba. En 0003, la misma entrada falló por request_presentation_identity. Otra prueba confirmó que tanto una organización ajena como una unidad base discordante fallan por request_material_identity. Las pruebas ejercitan la base de datos sin pasar por el servicio.

Con autoría SYSTEM se persistieron una creación y un cambio de cantidad, ambos con usuario nulo y consumos identificados. PostgreSQL rechazó atribuir el evento SYSTEM a un usuario. La preparación conservó al Bartender como autor del consumo y el servicio siguió denegándole la revisión. El [modelo de datos](MODELO_DATOS_I3.md) detalla cómo deberá seleccionar esta autoría el futuro servicio interno de T22 y los límites de las garantías ante SQL directo: la identidad entre tablas queda protegida por PostgreSQL; la autorización de aplicación, la actividad del catálogo y la construcción de la instantánea se validan en el servicio.

Commit funcional: `98508633b5db6b8aa0c5b8daf14d984db57ad670`. En el [run #60](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48966880932) pasaron **155/155 pruebas en 12,424 s** (152 anteriores y tres nuevas). Se aplicaron las migraciones, pasó Django check y makemigrations --check --dry-run confirmó que los modelos estaban al día. Entorno y comandos iguales a los del run #59.

Regresiones satisfactorias: [visual I1](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48966880940) y recorridos en Chromium con [artefacto T18](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48966880932/artifacts/16613770621), [T19](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48966880932/artifacts/16612679722) y [T20](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/actions/runs/48966880932/artifacts/16612719611). [SonarCloud](https://github.com/agustinleoarriola/47GIIN-inventarios-academico/runs/150608735570) aprobó el Quality Gate, con cero incidencias nuevas, cero Security Hotspots y cobertura publicada de código nuevo de 0,0 %. La PR queda pendiente de aceptación.

## Aceptación técnica independiente · 12/12/2026

Agustín Arriola aceptó T21 tras revisar cadbfd664f608612cff68ef8845cd726bc07ee97. Confirmó las 155 pruebas (11 específicas y 144 de regresión) en PostgreSQL 17.12 en 12,424 s, los recorridos visuales y el Quality Gate aprobado con cero incidencias nuevas y cero Security Hotspots. Verificó la identidad relacional de la migración 0003 y la autoría SYSTEM en creación y cambio de cantidad, conservando el actor del consumo y los permisos del Bartender. Los cambios desde 9850863 hasta la revisión fueron documentales.

La evidencia incluye la prueba con dos conexiones independientes, la reversión de la cantidad al fallar el evento y la conservación del historial. La aceptación cubre el modelo de T21. HU-I3-02 y HU-I3-03 siguen en curso y la cobertura de PT-I3-07, 08, 09, 12 y 13 continúa parcial para los escenarios que requieren T22/T23. Se conserva la estimación original de 3 h.
